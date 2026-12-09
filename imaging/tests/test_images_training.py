import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import nibabel as nib
import numpy as np
import torch
from PIL import Image
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage, generate_uid
from safetensors import safe_open

from workshop_ml import federation
from workshop_ml.images import binary_mask, open_image, rgb, windows
from workshop_ml.training import Patches, network, save_model, train


class TrainingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        torch.set_num_threads(1)

    def test_joint_augmentations_train_real_timm_encoder_and_smp_decoder(self):
        pixels = np.zeros((80, 80), dtype=np.uint8)
        pixels[20:40, 20:40] = 255
        path = self.root / "pair.png"
        Image.fromarray(pixels).save(path)
        case = {"image": path, "mask": path}
        data = Patches([case], size=64)
        image, mask = data[0]
        self.assertEqual(image.shape, (3, 64, 64))
        self.assertTrue(torch.equal(image[:1] > 0.5, mask.bool()))
        model = network()
        before = next(model.encoder.parameters()).detach().clone()
        progress = []
        train(model, data, 1, lambda done, total: progress.append((done, total)))
        self.assertFalse(torch.equal(before, next(model.encoder.parameters())))
        self.assertEqual(progress, [(0, 1), (1, 1)])
        checkpoint = self.root / "out.safetensors"
        save_model(model, checkpoint, "resnet18", "unet")
        with safe_open(checkpoint, framework="pt") as state:
            self.assertEqual(state.metadata()["encoder"], "resnet18")
            self.assertTrue(any("decoder" in key for key in state.keys()))
        with self.assertRaises(ValueError):
            network("missing-model")
        with self.assertRaises(ValueError):
            train(model, data, 0, lambda *_: None)
        with patch("torch.isfinite", return_value=False), self.assertRaises(ValueError):
            train(model, data, 1, lambda *_: None)

    def dicom(self, frames=1):
        meta = FileMetaDataset()
        meta.TransferSyntaxUID = ExplicitVRLittleEndian
        meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
        meta.MediaStorageSOPInstanceUID = generate_uid()
        path = self.root / "slice.dcm"
        ds = FileDataset(str(path), {}, file_meta=meta, preamble=b"\0" * 128)
        ds.Rows = 2
        ds.Columns = 2
        ds.SamplesPerPixel = 1
        ds.PhotometricInterpretation = "MONOCHROME1"
        ds.BitsStored = 16
        ds.BitsAllocated = 16
        ds.HighBit = 15
        ds.PixelRepresentation = 0
        ds.NumberOfFrames = frames
        ds.RescaleIntercept = -10
        ds.RescaleSlope = 2
        ds.PixelData = np.arange(4 * frames, dtype="<u2").tobytes()
        ds.save_as(path, enforce_file_format=True)
        return path

    def test_single_dicom_orientation_and_dynamic_range(self):
        path = self.dicom()
        with open_image(path) as src:
            values = src.region(0, 0, 0, 2, 2)
            self.assertEqual(values.tolist(), [[10, 8], [6, 4]])
            self.assertEqual(rgb(values).shape, (2, 2, 3))
        with open_image(path, mask=True) as src:
            self.assertEqual(src.region(0, 0, 0, 2, 2).tolist(), [[0, 1], [2, 3]])
        with self.assertRaises(ValueError), open_image(self.dicom(2)):
            pass
        self.assertFalse(rgb(np.ones((4, 4), dtype="float32")).any())
        with self.assertRaises(ValueError):
            rgb(np.full((4, 4), float("nan")))

    def test_annotation_preview_preserves_the_slice_grid_and_existing_files(self):
        from workshop_ml.annotation_image import export

        source = self.dicom()
        destination = self.root / "preview.png"
        export(source, destination)
        with Image.open(destination) as image:
            self.assertEqual(image.size, (2, 2))
            self.assertEqual(image.getpixel((0, 0)), (255, 255, 255))
            self.assertEqual(image.getpixel((1, 1)), (0, 0, 0))
        with self.assertRaises(FileExistsError):
            export(source, destination)
        with self.assertRaisesRegex(ValueError, "plane"):
            export(source, self.root / "invalid.png", 1)
        self.assertFalse((self.root / "invalid.png").exists())

    def test_dicom_slice_and_equivalent_png_give_the_same_segmentation_logits(self):
        slice_path = self.dicom()
        png = self.root / "display.png"
        Image.fromarray(np.array([[255, 170], [85, 0]], dtype=np.uint8)).save(png)
        mask = self.root / "annotation.png"
        Image.fromarray(np.array([[255, 255], [0, 0]], dtype=np.uint8)).save(mask)
        pairs = Patches([{"image": source, "mask": mask} for source in (slice_path, png)], size=32)
        dicom_image, dicom_mask = pairs[0]
        png_image, png_mask = pairs[1]
        torch.testing.assert_close(dicom_image, png_image, rtol=0, atol=0)
        self.assertTrue(torch.equal(dicom_mask, png_mask))
        with torch.inference_mode():
            outputs = network().eval()(torch.stack((dicom_image, png_image)))
        self.assertEqual(tuple(outputs.shape), (2, 1, 32, 32))
        torch.testing.assert_close(outputs[0], outputs[1])

    def test_indexed_png_uses_palette_colours_for_images_and_indices_for_masks(self):
        labels = np.array([[0, 1], [1, 0]], dtype=np.uint8)
        indexed = Image.fromarray(labels)
        indexed.putpalette([255, 0, 0, 0, 0, 255])
        path = self.root / "indexed.png"
        indexed.save(path)
        with open_image(path) as src:
            np.testing.assert_array_equal(
                rgb(src.region(0, 0, 0, 2, 2)), np.asarray(indexed.convert("RGB"))
            )
        with open_image(path, mask=True) as src:
            np.testing.assert_array_equal(binary_mask(src.region(0, 0, 0, 2, 2)), labels)

    def test_grayscale_png_with_alpha_preserves_pixel_intensity(self):
        grayscale = Image.fromarray(np.array([[50, 180]], dtype=np.uint8))
        alpha = Image.fromarray(np.array([[255, 0]], dtype=np.uint8))
        path = self.root / "grayscale_alpha.png"
        Image.merge("LA", (grayscale, alpha)).save(path)
        with open_image(path) as src:
            np.testing.assert_array_equal(
                rgb(src.region(0, 0, 0, 2, 1)), np.asarray(grayscale.convert("RGB"))
            )

    def test_volume_grids_masks_and_tiled_reads(self):
        path = self.root / "f.nii.gz"
        volume = np.zeros((5, 7, 2), dtype=np.int16)
        volume[2, 3, 1] = 8
        nib.save(nib.Nifti1Image(volume, np.eye(4)), path)
        with open_image(path) as src:
            self.assertEqual(src.region(1, 1, 2, 3, 4)[1, 1], 8)
            self.assertEqual(len(list(windows(src, 4, 1))), 8)
            with self.assertRaises(ValueError):
                list(windows(src, 4, 4))
        self.assertEqual(len(Patches([{"image": path, "mask": path}])), 2)
        mask = self.root / "mask.nii"
        nib.save(nib.Nifti1Image(volume, 2 * np.eye(4)), mask)
        with self.assertRaises(ValueError):
            Patches([{"image": path, "mask": mask}])
        nib.save(nib.Nifti1Image(np.zeros((2, 2)), np.eye(4)), mask)
        with self.assertRaises(ValueError), open_image(mask):
            pass
        with self.assertRaises(ValueError):
            Patches([])
        with self.assertRaises(ValueError):
            binary_mask(np.zeros(4))
        with self.assertRaises(ValueError):
            binary_mask(np.array([[[0, 1, 0]]]))
        self.assertEqual(binary_mask(np.ones((1, 1, 3))).item(), 1)
        import tifffile

        slide = self.root / "slide.tif"
        tifffile.imwrite(
            slide, np.zeros((64, 96, 3), dtype=np.uint8), tile=(32, 32), photometric="rgb"
        )
        with open_image(slide) as src:
            self.assertEqual(src.region(0, 40, 4, 24, 16).shape, (16, 24, 3))
        frame = Image.new("L", (9, 9))
        frame.save(self.root / "multi.tiff", save_all=True, append_images=[frame])
        with self.assertRaises(ValueError), open_image(self.root / "multi.tiff"):
            pass

    def test_site_protocol_and_local_manifest(self):
        file = self.root / "local.png"
        Image.new("L", (64, 64), 128).save(file)
        manifest = self.root / "manifest.json"

        def write(study, image):
            manifest.write_text(
                json.dumps({"study": study, "cases": [{"image": image, "mask": "local.png"}]})
            )

        write("study", "local.png")
        data = federation.dataset_at_site(self.root, "study")
        model = torch.nn.Conv2d(3, 1, 1)
        progress = []
        site = federation.Site(model, data, "study", 1, lambda d, t: progress.append((d, t)))
        config = {"study": "study", "round": 1, "rounds": 1}
        with patch.dict(
            os.environ, {"HOSPITAL_HOST": "alpha.localhost", "HOSPITAL_TOKEN": "fixture"}
        ):
            arrays, n, _ = site.fit(site.get_parameters({}), {**config, "challenge": "one"})
        self.assertEqual(n, 1)
        loss, n, _ = site.evaluate(arrays, config)
        self.assertGreater(loss, 0)
        self.assertTrue(site.finished)
        self.assertEqual(progress[-1], (2, 2))
        with self.assertRaises(ValueError):
            site.receive(arrays, {**config, "study": "another"})
        with self.assertRaises(ValueError):
            site.receive([np.zeros((2,))], config)
        with self.assertRaises(ValueError):
            federation.dataset_at_site(self.root, "other")
        write("study", str(Path(__file__).resolve()))
        with self.assertRaises(ValueError):
            federation.dataset_at_site(self.root, "study")
