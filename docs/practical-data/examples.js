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
  }
};
