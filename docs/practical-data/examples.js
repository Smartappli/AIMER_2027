window.EXAMPLES = {
  "nuclei": {
    "boxes": [
      [
        195,
        0,
        220,
        17
      ],
      [
        224,
        0,
        240,
        15
      ],
      [
        431,
        60,
        457,
        102
      ],
      [
        330,
        76,
        344,
        101
      ],
      [
        156,
        184,
        188,
        202
      ],
      [
        406,
        210,
        427,
        229
      ],
      [
        417,
        225,
        432,
        240
      ],
      [
        10,
        252,
        40,
        276
      ],
      [
        360,
        305,
        380,
        327
      ],
      [
        309,
        350,
        331,
        373
      ],
      [
        89,
        482,
        107,
        506
      ],
      [
        77,
        490,
        92,
        513
      ]
    ],
    "scores": [
      0.95,
      0.95,
      0.95,
      0.95,
      0.95,
      0.95,
      0.95,
      0.95,
      0.95,
      0.95,
      0.95,
      0.45
    ],
    "artifact": [
      500,
      290,
      530,
      318
    ],
    "artifactScore": 0.65,
    "runs": [
      {
        "threshold": 0.4,
        "remove": false,
        "count": 13,
        "tp": 12,
        "fp": 1,
        "fn": 0
      },
      {
        "threshold": 0.4,
        "remove": true,
        "count": 12,
        "tp": 12,
        "fp": 0,
        "fn": 0
      },
      {
        "threshold": 0.6,
        "remove": false,
        "count": 12,
        "tp": 11,
        "fp": 1,
        "fn": 1
      },
      {
        "threshold": 0.6,
        "remove": true,
        "count": 11,
        "tp": 11,
        "fp": 0,
        "fn": 1
      },
      {
        "threshold": 0.8,
        "remove": false,
        "count": 11,
        "tp": 11,
        "fp": 0,
        "fn": 1
      },
      {
        "threshold": 0.8,
        "remove": true,
        "count": 11,
        "tp": 11,
        "fp": 0,
        "fn": 1
      }
    ]
  },
  "masks": {
    "sky": [
      1.0,
      0.998089,
      0.996218,
      0.994372,
      0.992548,
      0.990795,
      0.989077,
      0.987424,
      0.985955
    ],
    "cracks": [
      1.0,
      0.682495,
      0.364989,
      0.108434,
      0.028349,
      0.017009,
      0.010631,
      0.00567,
      0.003544
    ]
  },
  "digits": {
    "train": [
      0,
      0,
      7,
      11,
      11,
      6,
      0,
      0,
      0,
      9,
      16,
      12,
      10,
      14,
      0,
      0,
      0,
      5,
      2,
      0,
      4,
      14,
      0,
      0,
      0,
      0,
      1,
      5,
      14,
      6,
      0,
      0,
      0,
      1,
      15,
      16,
      16,
      10,
      0,
      0,
      0,
      0,
      7,
      4,
      4,
      15,
      6,
      0,
      0,
      0,
      5,
      4,
      8,
      13,
      12,
      0,
      0,
      0,
      14,
      16,
      12,
      10,
      1,
      0
    ],
    "test": [
      0,
      0,
      7,
      15,
      13,
      1,
      0,
      0,
      0,
      8,
      13,
      6,
      15,
      4,
      0,
      0,
      0,
      2,
      1,
      13,
      13,
      0,
      0,
      0,
      0,
      0,
      2,
      15,
      11,
      1,
      0,
      0,
      0,
      0,
      0,
      1,
      12,
      12,
      1,
      0,
      0,
      0,
      0,
      0,
      1,
      10,
      8,
      0,
      0,
      0,
      8,
      4,
      5,
      14,
      9,
      0,
      0,
      0,
      7,
      13,
      13,
      9,
      0,
      0
    ],
    "label": 3,
    "runs": [
      {
        "kind": "copy",
        "files": 1,
        "pixels": 1,
        "orientations": 1
      },
      {
        "kind": "recode",
        "files": 0,
        "pixels": 1,
        "orientations": 1
      },
      {
        "kind": "mirror",
        "files": 0,
        "pixels": 0,
        "orientations": 1
      },
      {
        "kind": "fresh",
        "files": 0,
        "pixels": 0,
        "orientations": 0
      }
    ]
  },
  "planes": {
    "width": 256,
    "height": 256,
    "threshold": 128,
    "runs": [
      {
        "plane": 0,
        "z": 22,
        "file": "views/plane-0.png",
        "bright": 7057
      },
      {
        "plane": 1,
        "z": 34,
        "file": "views/plane-1.png",
        "bright": 21734
      },
      {
        "plane": 2,
        "z": 46,
        "file": "views/plane-2.png",
        "bright": 8547
      }
    ]
  },
  "tiles": {
    "file": "views/tiles.jpg",
    "width": 1280,
    "height": 816,
    "size": 704,
    "target": [
      608,
      272,
      832,
      512
    ],
    "runs": [
      {
        "overlap": 0,
        "boxes": [
          [
            0,
            0,
            704,
            704
          ],
          [
            704,
            0,
            1280,
            704
          ],
          [
            0,
            704,
            704,
            816
          ],
          [
            704,
            704,
            1280,
            816
          ]
        ],
        "covering": []
      },
      {
        "overlap": 48,
        "boxes": [
          [
            0,
            0,
            704,
            704
          ],
          [
            656,
            0,
            1280,
            704
          ],
          [
            0,
            656,
            704,
            816
          ],
          [
            656,
            656,
            1280,
            816
          ]
        ],
        "covering": []
      },
      {
        "overlap": 96,
        "boxes": [
          [
            0,
            0,
            704,
            704
          ],
          [
            608,
            0,
            1280,
            704
          ],
          [
            0,
            608,
            704,
            816
          ],
          [
            608,
            608,
            1280,
            816
          ]
        ],
        "covering": [
          1
        ]
      },
      {
        "overlap": 144,
        "boxes": [
          [
            0,
            0,
            704,
            704
          ],
          [
            560,
            0,
            1264,
            704
          ],
          [
            1120,
            0,
            1280,
            704
          ],
          [
            0,
            560,
            704,
            816
          ],
          [
            560,
            560,
            1264,
            816
          ],
          [
            1120,
            560,
            1280,
            816
          ]
        ],
        "covering": [
          1
        ]
      },
      {
        "overlap": 192,
        "boxes": [
          [
            0,
            0,
            704,
            704
          ],
          [
            512,
            0,
            1216,
            704
          ],
          [
            1024,
            0,
            1280,
            704
          ],
          [
            0,
            512,
            704,
            816
          ],
          [
            512,
            512,
            1216,
            816
          ],
          [
            1024,
            512,
            1280,
            816
          ]
        ],
        "covering": [
          1
        ]
      }
    ]
  },
  "boxes": {
    "image": "review/coffee.png",
    "width": 600,
    "height": 400,
    "reference": [
      172,
      18,
      412,
      310
    ],
    "runs": [
      {
        "offset": 0,
        "box": [
          172,
          18,
          412,
          310
        ],
        "iou": 1.0,
        "match50": true,
        "match75": true,
        "count": 1
      },
      {
        "offset": 10,
        "box": [
          182,
          18,
          422,
          310
        ],
        "iou": 0.92,
        "match50": true,
        "match75": true,
        "count": 1
      },
      {
        "offset": 20,
        "box": [
          192,
          18,
          432,
          310
        ],
        "iou": 0.8461538461538461,
        "match50": true,
        "match75": true,
        "count": 1
      },
      {
        "offset": 30,
        "box": [
          202,
          18,
          442,
          310
        ],
        "iou": 0.7777777777777778,
        "match50": true,
        "match75": true,
        "count": 1
      },
      {
        "offset": 40,
        "box": [
          212,
          18,
          452,
          310
        ],
        "iou": 0.7142857142857143,
        "match50": true,
        "match75": false,
        "count": 1
      },
      {
        "offset": 50,
        "box": [
          222,
          18,
          462,
          310
        ],
        "iou": 0.6551724137931034,
        "match50": true,
        "match75": false,
        "count": 1
      },
      {
        "offset": 60,
        "box": [
          232,
          18,
          472,
          310
        ],
        "iou": 0.6,
        "match50": true,
        "match75": false,
        "count": 1
      },
      {
        "offset": 70,
        "box": [
          242,
          18,
          482,
          310
        ],
        "iou": 0.5483870967741935,
        "match50": true,
        "match75": false,
        "count": 1
      },
      {
        "offset": 80,
        "box": [
          252,
          18,
          492,
          310
        ],
        "iou": 0.5,
        "match50": true,
        "match75": false,
        "count": 1
      },
      {
        "offset": 90,
        "box": [
          262,
          18,
          502,
          310
        ],
        "iou": 0.45454545454545453,
        "match50": false,
        "match75": false,
        "count": 1
      },
      {
        "offset": 100,
        "box": [
          272,
          18,
          512,
          310
        ],
        "iou": 0.4117647058823529,
        "match50": false,
        "match75": false,
        "count": 1
      }
    ]
  },
  "agreement": {
    "image": "review/horse.png",
    "width": 400,
    "height": 328,
    "columns": 4,
    "rows": 4,
    "coverage": [
      0.0,
      0.0,
      0.1852439024390244,
      0.5057317073170732,
      0.6485365853658537,
      0.931219512195122,
      0.9565853658536585,
      0.1770731707317073,
      0.5746341463414634,
      0.2874390243902439,
      0.5221951219512195,
      0.0052439024390243906,
      0.10060975609756098,
      0.08060975609756098,
      0.17109756097560977,
      0.0
    ],
    "a": [
      false,
      false,
      false,
      true,
      true,
      true,
      true,
      false,
      true,
      true,
      true,
      false,
      false,
      false,
      false,
      false
    ],
    "runs": [
      {
        "threshold": 10,
        "b": [
          false,
          false,
          true,
          true,
          true,
          true,
          true,
          true,
          true,
          true,
          true,
          false,
          true,
          false,
          true,
          false
        ],
        "both": 7,
        "aOnly": 0,
        "bOnly": 4,
        "neither": 5,
        "observed": 0.75,
        "positive": 0.7777777777777778,
        "negative": 0.7142857142857143,
        "kappa": 0.5223880597014925
      },
      {
        "threshold": 15,
        "b": [
          false,
          false,
          true,
          true,
          true,
          true,
          true,
          true,
          true,
          true,
          true,
          false,
          false,
          false,
          true,
          false
        ],
        "both": 7,
        "aOnly": 0,
        "bOnly": 3,
        "neither": 6,
        "observed": 0.8125,
        "positive": 0.8235294117647058,
        "negative": 0.8,
        "kappa": 0.6363636363636364
      },
      {
        "threshold": 20,
        "b": [
          false,
          false,
          false,
          true,
          true,
          true,
          true,
          false,
          true,
          true,
          true,
          false,
          false,
          false,
          false,
          false
        ],
        "both": 7,
        "aOnly": 0,
        "bOnly": 0,
        "neither": 9,
        "observed": 1.0,
        "positive": 1.0,
        "negative": 1.0,
        "kappa": 1.0
      },
      {
        "threshold": 30,
        "b": [
          false,
          false,
          false,
          true,
          true,
          true,
          true,
          false,
          true,
          false,
          true,
          false,
          false,
          false,
          false,
          false
        ],
        "both": 6,
        "aOnly": 1,
        "bOnly": 0,
        "neither": 9,
        "observed": 0.9375,
        "positive": 0.9230769230769231,
        "negative": 0.9473684210526315,
        "kappa": 0.8709677419354839
      },
      {
        "threshold": 60,
        "b": [
          false,
          false,
          false,
          false,
          true,
          true,
          true,
          false,
          false,
          false,
          false,
          false,
          false,
          false,
          false,
          false
        ],
        "both": 3,
        "aOnly": 4,
        "bOnly": 0,
        "neither": 9,
        "observed": 0.75,
        "positive": 0.6,
        "negative": 0.8181818181818182,
        "kappa": 0.4576271186440678
      }
    ]
  },
  "coverage": {
    "classes": [
      "brickface",
      "sky",
      "foliage",
      "cement",
      "window",
      "path",
      "grass"
    ],
    "rgb": [
      [
        7,
        4,
        8
      ],
      [
        118,
        124,
        142
      ],
      [
        1,
        3,
        6
      ],
      [
        36,
        35,
        48
      ],
      [
        0,
        0,
        0
      ],
      [
        56,
        56,
        78
      ],
      [
        17,
        28,
        25
      ]
    ],
    "runs": [
      {
        "restored": false,
        "added": false,
        "images": 6,
        "annotated": 5,
        "status": "partial",
        "counts": [
          1,
          1,
          1,
          1,
          0,
          1,
          0
        ]
      },
      {
        "restored": false,
        "added": true,
        "images": 7,
        "annotated": 6,
        "status": "partial",
        "counts": [
          1,
          1,
          1,
          1,
          0,
          1,
          1
        ]
      },
      {
        "restored": true,
        "added": false,
        "images": 6,
        "annotated": 6,
        "status": "ready",
        "counts": [
          1,
          1,
          1,
          1,
          1,
          1,
          0
        ]
      },
      {
        "restored": true,
        "added": true,
        "images": 7,
        "annotated": 7,
        "status": "ready",
        "counts": [
          1,
          1,
          1,
          1,
          1,
          1,
          1
        ]
      }
    ]
  },
  "federated": {
    "sites": [
      "Biscoe",
      "Dream",
      "Torgersen"
    ],
    "sizes": [
      168,
      124,
      52
    ],
    "runs": [
      {
        "absent": null,
        "raw": [
          168,
          124,
          52
        ],
        "capped": [
          168,
          124,
          52
        ]
      },
      {
        "absent": "Biscoe",
        "raw": [
          0,
          124,
          52
        ],
        "capped": [
          0,
          52,
          52
        ]
      },
      {
        "absent": "Dream",
        "raw": [
          168,
          0,
          52
        ],
        "capped": [
          52,
          0,
          52
        ]
      },
      {
        "absent": "Torgersen",
        "raw": [
          168,
          124,
          0
        ],
        "capped": [
          124,
          124,
          0
        ]
      }
    ]
  },
  "quorum": {
    "stations": [
      {
        "name": "Changping",
        "observed": 3
      },
      {
        "name": "Gucheng",
        "observed": 6
      },
      {
        "name": "Dongsi",
        "observed": 9
      }
    ],
    "prediction": 4,
    "runs": [
      {
        "tolerance": 0,
        "quorum": 2,
        "voters": [
          "Changping",
          "Dongsi",
          "Gucheng"
        ],
        "decision": "quarantine"
      },
      {
        "tolerance": 0,
        "quorum": 3,
        "voters": [
          "Changping",
          "Dongsi",
          "Gucheng"
        ],
        "decision": "quarantine"
      },
      {
        "tolerance": 1,
        "quorum": 2,
        "voters": [
          "Dongsi",
          "Gucheng"
        ],
        "decision": "quarantine"
      },
      {
        "tolerance": 1,
        "quorum": 3,
        "voters": [
          "Dongsi",
          "Gucheng"
        ],
        "decision": "approved"
      },
      {
        "tolerance": 2,
        "quorum": 2,
        "voters": [
          "Dongsi"
        ],
        "decision": "approved"
      },
      {
        "tolerance": 2,
        "quorum": 3,
        "voters": [
          "Dongsi"
        ],
        "decision": "approved"
      },
      {
        "tolerance": 3,
        "quorum": 2,
        "voters": [
          "Dongsi"
        ],
        "decision": "approved"
      },
      {
        "tolerance": 3,
        "quorum": 3,
        "voters": [
          "Dongsi"
        ],
        "decision": "approved"
      },
      {
        "tolerance": 4,
        "quorum": 2,
        "voters": [
          "Dongsi"
        ],
        "decision": "approved"
      },
      {
        "tolerance": 4,
        "quorum": 3,
        "voters": [
          "Dongsi"
        ],
        "decision": "approved"
      },
      {
        "tolerance": 5,
        "quorum": 2,
        "voters": [],
        "decision": "approved"
      },
      {
        "tolerance": 5,
        "quorum": 3,
        "voters": [],
        "decision": "approved"
      }
    ]
  },
  "topic": {
    "image": "decisions/microscopy.png",
    "terms": [
      "microscopy",
      "nuclei",
      "segmentation",
      "ALPHA_17"
    ],
    "runs": [
      {
        "local": "",
        "public": ""
      },
      {
        "local": "ALPHA_17",
        "public": ""
      },
      {
        "local": "segmentation",
        "public": "segmentation"
      },
      {
        "local": "segmentation ALPHA_17",
        "public": ""
      },
      {
        "local": "nuclei",
        "public": "nuclei"
      },
      {
        "local": "nuclei ALPHA_17",
        "public": ""
      },
      {
        "local": "nuclei segmentation",
        "public": "nuclei segmentation"
      },
      {
        "local": "nuclei segmentation ALPHA_17",
        "public": ""
      },
      {
        "local": "microscopy",
        "public": "microscopy"
      },
      {
        "local": "microscopy ALPHA_17",
        "public": ""
      },
      {
        "local": "microscopy segmentation",
        "public": "microscopy segmentation"
      },
      {
        "local": "microscopy segmentation ALPHA_17",
        "public": ""
      },
      {
        "local": "microscopy nuclei",
        "public": "microscopy nuclei"
      },
      {
        "local": "microscopy nuclei ALPHA_17",
        "public": ""
      },
      {
        "local": "microscopy nuclei segmentation",
        "public": "microscopy nuclei segmentation"
      },
      {
        "local": "microscopy nuclei segmentation ALPHA_17",
        "public": ""
      }
    ]
  },
  "polarity": {
    "runs": {
      "MONOCHROME2/0": {
        "min": 126,
        "max": 217,
        "mae": 56.3231
      },
      "MONOCHROME2/-255": {
        "min": -129,
        "max": -38,
        "mae": 198.6797
      },
      "MONOCHROME1/0": {
        "min": -217,
        "max": -126,
        "mae": 255.0
      },
      "MONOCHROME1/-255": {
        "min": 38,
        "max": 129,
        "mae": 0.0
      }
    }
  },
  "geometry": {
    "shape": [
      160,
      160,
      3
    ],
    "runs": {
      "1.24/0": {
        "aligned": true,
        "area": 8695,
        "last_x": 197.16
      },
      "1.24/24.8": {
        "aligned": false,
        "area": null,
        "last_x": 221.96
      },
      "2.48/0": {
        "aligned": false,
        "area": null,
        "last_x": 394.32
      },
      "2.48/24.8": {
        "aligned": false,
        "area": null,
        "last_x": 419.12
      }
    }
  },
  "occlusion": {
    "score": 0.45206,
    "mean_rgb": [
      148,
      111,
      87
    ],
    "runs": {
      "zero": [
        0.052845,
        0.044054,
        0.047868,
        0.047311,
        0.045803,
        0.049713,
        0.055963,
        0.0472,
        0.061303
      ],
      "mean": [
        0.002616,
        -0.006174,
        -0.002361,
        -0.002918,
        -0.004426,
        -0.000516,
        0.005734,
        -0.003029,
        0.011074
      ]
    }
  },
  "inventory": {
    "runs": {
      "A": {
        "pairs": [
          [
            "a",
            "a"
          ],
          [
            "b",
            "b"
          ]
        ],
        "fingerprint": "a2c9ea15fb897a2cfed81d809d2b3802e6e7764531f0ed16cdf7a09d7e1161a6",
        "class_counts": [
          23391
        ],
        "samples": 2
      },
      "B": {
        "pairs": [
          [
            "b",
            "b"
          ],
          [
            "a",
            "a"
          ]
        ],
        "fingerprint": "a2c9ea15fb897a2cfed81d809d2b3802e6e7764531f0ed16cdf7a09d7e1161a6",
        "class_counts": [
          23391
        ],
        "samples": 2
      },
      "C": {
        "pairs": [
          [
            "a",
            "b"
          ],
          [
            "b",
            "a"
          ]
        ],
        "fingerprint": "a8a4a7f41061161a9ca51d0c31b6d1e21f0e8a2f811a2b71f0b728b2f7987d57",
        "class_counts": [
          23391
        ],
        "samples": 2
      }
    }
  },
  "subjects": {
    "rows": [
      {
        "subject": "1",
        "activity": "1"
      },
      {
        "subject": "1",
        "activity": "4"
      },
      {
        "subject": "3",
        "activity": "1"
      },
      {
        "subject": "3",
        "activity": "4"
      },
      {
        "subject": "5",
        "activity": "1"
      },
      {
        "subject": "5",
        "activity": "4"
      },
      {
        "subject": "6",
        "activity": "1"
      },
      {
        "subject": "6",
        "activity": "4"
      }
    ],
    "runs": {
      "train/train": {
        "roles": [
          "train",
          "train",
          "train",
          "train",
          "test",
          "train",
          "test",
          "test"
        ],
        "train": 5,
        "test": 3,
        "shared": 1
      },
      "train/test": {
        "roles": [
          "train",
          "train",
          "train",
          "train",
          "test",
          "test",
          "test",
          "test"
        ],
        "train": 4,
        "test": 4,
        "shared": 0
      },
      "test/train": {
        "roles": [
          "train",
          "train",
          "train",
          "test",
          "test",
          "train",
          "test",
          "test"
        ],
        "train": 4,
        "test": 4,
        "shared": 2
      },
      "test/test": {
        "roles": [
          "train",
          "train",
          "train",
          "test",
          "test",
          "test",
          "test",
          "test"
        ],
        "train": 3,
        "test": 5,
        "shared": 1
      }
    }
  },
  "bootstrap": {
    "seed": 2027,
    "resamples": 2000,
    "values": [
      14,
      14,
      13,
      15,
      14,
      17,
      14,
      15,
      14,
      15,
      15,
      16,
      14,
      11,
      12,
      15,
      13,
      14,
      17,
      15,
      17,
      15,
      10,
      17,
      19,
      16,
      16,
      15,
      14,
      16,
      16,
      15,
      15,
      14,
      15,
      12,
      13,
      15,
      13,
      15,
      13,
      13,
      13,
      16,
      19,
      14,
      16,
      14,
      15,
      14
    ],
    "runs": {
      "5": {
        "mean": 14,
        "low": 13.4,
        "high": 14.6,
        "width": 1.2
      },
      "10": {
        "mean": 14.5,
        "low": 13.9,
        "high": 15.2,
        "width": 1.3
      },
      "20": {
        "mean": 14.35,
        "low": 13.74875,
        "high": 14.95,
        "width": 1.20125
      },
      "50": {
        "mean": 14.64,
        "low": 14.16,
        "high": 15.1,
        "width": 0.94
      }
    }
  },
  "protocol": {
    "size": 178,
    "reference": "2/1",
    "runs": {
      "1.5/1": {
        "checkpoint_sha256": "cde45a6a38376e74b99ae915cb767364a14c31cbe57a78dc2b47ebd76cb80c52",
        "protocol_sha256": "12a143cd3c7a119514ec1e0f3b5102c8c30ec561cf61521fac51c3ef8a364cdd",
        "correct": 165,
        "match": false
      },
      "1.5/2": {
        "checkpoint_sha256": "cde45a6a38376e74b99ae915cb767364a14c31cbe57a78dc2b47ebd76cb80c52",
        "protocol_sha256": "58c9206230c58ce7f01b99589099f28a9d422f48120d02a1d414f728165eb7de",
        "correct": 156,
        "match": false
      },
      "2/1": {
        "checkpoint_sha256": "560da47137a8581d25465c066c00fb73bde0e019f161089e687c0219484deda0",
        "protocol_sha256": "12a143cd3c7a119514ec1e0f3b5102c8c30ec561cf61521fac51c3ef8a364cdd",
        "correct": 146,
        "match": true
      },
      "2/2": {
        "checkpoint_sha256": "560da47137a8581d25465c066c00fb73bde0e019f161089e687c0219484deda0",
        "protocol_sha256": "58c9206230c58ce7f01b99589099f28a9d422f48120d02a1d414f728165eb7de",
        "correct": 166,
        "match": false
      }
    }
  },
  "search": {
    "traits": {
      "bass": "eggs aquatic predator toothed fins",
      "chicken": "feathers eggs airborne",
      "dolphin": "milk aquatic predator toothed fins",
      "duck": "feathers eggs airborne aquatic",
      "kiwi": "feathers eggs predator",
      "penguin": "feathers eggs aquatic predator"
    },
    "runs": {
      "fins aquatic": [
        {
          "animal": "bass",
          "cosine": 0.839
        },
        {
          "animal": "dolphin",
          "cosine": 0.73
        },
        {
          "animal": "penguin",
          "cosine": 0.382
        },
        {
          "animal": "duck",
          "cosine": 0.342
        },
        {
          "animal": "chicken",
          "cosine": 0.0
        },
        {
          "animal": "kiwi",
          "cosine": 0.0
        }
      ],
      "feathers airborne": [
        {
          "animal": "chicken",
          "cosine": 0.964
        },
        {
          "animal": "duck",
          "cosine": 0.855
        },
        {
          "animal": "kiwi",
          "cosine": 0.382
        },
        {
          "animal": "penguin",
          "cosine": 0.327
        },
        {
          "animal": "bass",
          "cosine": 0.0
        },
        {
          "animal": "dolphin",
          "cosine": 0.0
        }
      ],
      "feathers aquatic": [
        {
          "animal": "penguin",
          "cosine": 0.839
        },
        {
          "animal": "duck",
          "cosine": 0.753
        },
        {
          "animal": "kiwi",
          "cosine": 0.49
        },
        {
          "animal": "chicken",
          "cosine": 0.425
        },
        {
          "animal": "bass",
          "cosine": 0.317
        },
        {
          "animal": "dolphin",
          "cosine": 0.276
        }
      ],
      "feathers aquatic predator": [
        {
          "animal": "penguin",
          "cosine": 0.965
        },
        {
          "animal": "kiwi",
          "cosine": 0.751
        },
        {
          "animal": "duck",
          "cosine": 0.577
        },
        {
          "animal": "bass",
          "cosine": 0.486
        },
        {
          "animal": "dolphin",
          "cosine": 0.423
        },
        {
          "animal": "chicken",
          "cosine": 0.326
        }
      ]
    }
  },
  "stitch": {
    "boxes": [
      [
        12,
        22,
        53,
        62
      ],
      [
        64,
        15,
        111,
        62
      ],
      [
        73,
        15,
        120,
        62
      ],
      [
        124,
        15,
        172,
        62
      ]
    ],
    "iou": 0.67857,
    "runs": {
      "0.4": {
        "kept": [
          0,
          1,
          3
        ]
      },
      "0.6": {
        "kept": [
          0,
          1,
          3
        ]
      },
      "0.8": {
        "kept": [
          0,
          1,
          2,
          3
        ]
      }
    }
  },
  "crop": {
    "original": [
      110,
      81,
      197,
      302
    ],
    "crop": [
      80,
      60,
      160,
      250
    ],
    "runs": {
      "0/0": {
        "box": [
          110,
          81,
          197,
          302
        ],
        "valid": false,
        "error": 140
      },
      "0/60": {
        "box": [
          110,
          21,
          197,
          242
        ],
        "valid": false,
        "error": 80
      },
      "60/0": {
        "box": [
          50,
          81,
          137,
          302
        ],
        "valid": false,
        "error": 80
      },
      "60/60": {
        "box": [
          50,
          21,
          137,
          242
        ],
        "valid": true,
        "error": 20
      },
      "80/0": {
        "box": [
          30,
          81,
          117,
          302
        ],
        "valid": false,
        "error": 60
      },
      "80/60": {
        "box": [
          30,
          21,
          117,
          242
        ],
        "valid": true,
        "error": 0
      }
    }
  },
  "paired": {
    "runs": {
      "A": {
        "baseline": 0.7809,
        "candidate": 0.8333,
        "lost": 1
      },
      "B": {
        "baseline": 0.7809,
        "candidate": 0.8064,
        "lost": 0
      },
      "C": {
        "baseline": 0.7809,
        "candidate": 0.6552,
        "lost": 0
      }
    }
  },
  "target": {
    "bands": [
      [
        92,
        84,
        84,
        101,
        92,
        84,
        102,
        88,
        84
      ],
      [
        115,
        102,
        102,
        126,
        112,
        103,
        126,
        121,
        107
      ],
      [
        120,
        106,
        102,
        133,
        118,
        104,
        134,
        128,
        113
      ],
      [
        94,
        79,
        83,
        103,
        85,
        81,
        104,
        100,
        87
      ]
    ],
    "classes": [
      3,
      4,
      5,
      7,
      2,
      1
    ],
    "runs": {
      "count": {
        "ready": false,
        "annotated": 0
      },
      "classification": {
        "ready": true,
        "annotated": 6
      },
      "segmentation": {
        "ready": false,
        "annotated": 0
      }
    }
  },
  "balance": {
    "original": [
      70,
      70,
      70
    ],
    "limit": 8.0,
    "runs": {
      "0": {
        "counts": [
          70,
          50,
          30
        ],
        "points": 13.3333,
        "accepted": false
      },
      "10": {
        "counts": [
          70,
          50,
          40
        ],
        "points": 10.4167,
        "accepted": false
      },
      "20": {
        "counts": [
          70,
          50,
          50
        ],
        "points": 7.8431,
        "accepted": true
      },
      "30": {
        "counts": [
          70,
          50,
          60
        ],
        "points": 5.5556,
        "accepted": true
      },
      "40": {
        "counts": [
          70,
          50,
          70
        ],
        "points": 7.0175,
        "accepted": true
      }
    }
  },
  "fixed": {
    "scale": 1048576,
    "values": [
      126.201,
      125.201,
      125.951
    ],
    "runs": {
      "1": {
        "maximum": 126.201,
        "micro_error": null
      },
      "2": {
        "maximum": 63.1005,
        "micro_error": null
      },
      "4": {
        "maximum": 31.55025,
        "micro_error": 0.2136
      },
      "8": {
        "maximum": 15.775125,
        "micro_error": 3.6011
      },
      "16": {
        "maximum": 7.887562,
        "micro_error": 4.0283
      }
    }
  },
  "cell": {
    "rows": [
      [
        "hr",
        "casual",
        "registered",
        "cnt"
      ],
      [
        "0",
        "3",
        "13",
        "16"
      ],
      [
        "1",
        "8",
        "32",
        "40"
      ],
      [
        "2",
        "5",
        "27",
        "32"
      ],
      [
        "3",
        "3",
        "10",
        "13"
      ]
    ],
    "runs": {
      "2/2": {
        "value": "3",
        "confirmed": false
      },
      "2/3": {
        "value": "13",
        "confirmed": true
      },
      "2/4": {
        "value": "16",
        "confirmed": false
      },
      "3/2": {
        "value": "8",
        "confirmed": false
      },
      "3/3": {
        "value": "32",
        "confirmed": false
      },
      "3/4": {
        "value": "40",
        "confirmed": false
      },
      "4/2": {
        "value": "5",
        "confirmed": false
      },
      "4/3": {
        "value": "27",
        "confirmed": false
      },
      "4/4": {
        "value": "32",
        "confirmed": false
      },
      "5/2": {
        "value": "3",
        "confirmed": false
      },
      "5/3": {
        "value": "10",
        "confirmed": false
      },
      "5/4": {
        "value": "13",
        "confirmed": false
      }
    }
  },
  "citation": {
    "passages": [
      "chevrolet chevelle malibu \u00b7 8 cyl \u00b7 18 mpg",
      "buick skylark 320 \u00b7 8 cyl \u00b7 15 mpg",
      "plymouth satellite \u00b7 8 cyl \u00b7 18 mpg"
    ],
    "quotes": {
      "A": "8 cyl \u00b7 18 mpg",
      "B": "chevrolet chevelle malibu",
      "C": "malibu \u00b7 8 cyl \u00b7 18 mpg"
    },
    "runs": {
      "A/15": {
        "status": "ambiguous"
      },
      "A/18": {
        "status": "ambiguous"
      },
      "B/15": {
        "status": "unsupported"
      },
      "B/18": {
        "status": "unsupported"
      },
      "C/15": {
        "status": "unsupported"
      },
      "C/18": {
        "status": "supported"
      }
    }
  }
};
