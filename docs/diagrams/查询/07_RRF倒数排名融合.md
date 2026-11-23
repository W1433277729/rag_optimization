---

excalidraw-plugin: parsed
tags: [excalidraw]

---
==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠==


# Excalidraw Data

## Text Elements
倒数排名融合排序流程 (RRF) ^tt7001x

本地向量召回
权重 0.5 ^tx7003x

1. 通道读取校验
仅融合本地与HyDE ^tx7005x

2. RRF 融合累加
按块ID算 1/(60+名次) ^tx7007x

3. 排序与截断
降序取 Top-15 候选 ^tx7009x

融合结果输出
汇入跨编码器精排 ^tx7011x

HyDE 增强召回
权重 0.5 ^tx7013x

空通道降级
双路全空返空不抛错 ^tx7015x

脏数据与键兜底
缺块ID使用匿名占位 ^tx7017x

多起点汇聚 ^tx7020x

单/双路空 ^tx7022x

封装加权通道 ^tx7024x

键兜底 ^tx7026x

k=60 ^tx7028x

Top-15 ^tx7030x

%%
## Drawing
```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "https://github.com/zsviczian/obsidian-excalidraw-plugin/releases/tag/2.0.0",
  "elements": [
    {
      "id": "tt7001x",
      "type": "text",
      "x": 60,
      "y": 20,
      "width": 405,
      "height": 30.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 91104,
      "version": 1,
      "versionNonce": 91201,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "倒数排名融合排序流程 (RRF)",
      "fontSize": 24,
      "fontFamily": 1,
      "textAlign": "left",
      "verticalAlign": "top",
      "containerId": null,
      "originalText": "倒数排名融合排序流程 (RRF)",
      "lineHeight": 1.25
    },
    {
      "id": "nd7002x",
      "type": "rectangle",
      "x": 70.0,
      "y": 126.0,
      "width": 250,
      "height": 104,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#b2f2bb",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 3
      },
      "seed": 91298,
      "version": 1,
      "versionNonce": 91395,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx7003x",
          "type": "text"
        },
        {
          "id": "ar7018x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false
    },
    {
      "id": "tx7003x",
      "type": "text",
      "x": 124.0,
      "y": 160.5,
      "width": 142,
      "height": 35.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 91492,
      "version": 1,
      "versionNonce": 91589,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "本地向量召回\n权重 0.5",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd7002x",
      "originalText": "本地向量召回\n权重 0.5",
      "lineHeight": 1.25
    },
    {
      "id": "nd7004x",
      "type": "ellipse",
      "x": 450.0,
      "y": 124.0,
      "width": 250,
      "height": 108,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#ffffff",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 91686,
      "version": 1,
      "versionNonce": 91783,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx7005x",
          "type": "text"
        },
        {
          "id": "ar7018x",
          "type": "arrow"
        },
        {
          "id": "ar7019x",
          "type": "arrow"
        },
        {
          "id": "ar7021x",
          "type": "arrow"
        },
        {
          "id": "ar7023x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false
    },
    {
      "id": "tx7005x",
      "type": "text",
      "x": 492.5,
      "y": 160.5,
      "width": 165,
      "height": 35.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 91880,
      "version": 1,
      "versionNonce": 91977,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "1. 通道读取校验\n仅融合本地与HyDE",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd7004x",
      "originalText": "1. 通道读取校验\n仅融合本地与HyDE",
      "lineHeight": 1.25
    },
    {
      "id": "nd7006x",
      "type": "ellipse",
      "x": 830.0,
      "y": 124.0,
      "width": 250,
      "height": 108,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#ffffff",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 92074,
      "version": 1,
      "versionNonce": 92171,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx7007x",
          "type": "text"
        },
        {
          "id": "ar7023x",
          "type": "arrow"
        },
        {
          "id": "ar7025x",
          "type": "arrow"
        },
        {
          "id": "ar7027x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false
    },
    {
      "id": "tx7007x",
      "type": "text",
      "x": 851.5,
      "y": 160.5,
      "width": 207,
      "height": 35.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 92268,
      "version": 1,
      "versionNonce": 92365,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "2. RRF 融合累加\n按块ID算 1/(60+名次)",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd7006x",
      "originalText": "2. RRF 融合累加\n按块ID算 1/(60+名次)",
      "lineHeight": 1.25
    },
    {
      "id": "nd7008x",
      "type": "ellipse",
      "x": 1210.0,
      "y": 124.0,
      "width": 250,
      "height": 108,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#ffffff",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 92462,
      "version": 1,
      "versionNonce": 92559,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx7009x",
          "type": "text"
        },
        {
          "id": "ar7027x",
          "type": "arrow"
        },
        {
          "id": "ar7029x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false
    },
    {
      "id": "tx7009x",
      "type": "text",
      "x": 1268.5,
      "y": 160.5,
      "width": 133,
      "height": 35.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 92656,
      "version": 1,
      "versionNonce": 92753,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "3. 排序与截断\n降序取 Top-15 候选",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd7008x",
      "originalText": "3. 排序与截断\n降序取 Top-15 候选",
      "lineHeight": 1.25
    },
    {
      "id": "nd7010x",
      "type": "rectangle",
      "x": 1590.0,
      "y": 126.0,
      "width": 250,
      "height": 104,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#e9d8d0",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 3
      },
      "seed": 92850,
      "version": 1,
      "versionNonce": 92947,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx7011x",
          "type": "text"
        },
        {
          "id": "ar7029x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false
    },
    {
      "id": "tx7011x",
      "type": "text",
      "x": 1632.0,
      "y": 160.5,
      "width": 166,
      "height": 35.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 93044,
      "version": 1,
      "versionNonce": 93141,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "融合结果输出\n汇入跨编码器精排",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd7010x",
      "originalText": "融合结果输出\n汇入跨编码器精排",
      "lineHeight": 1.25
    },
    {
      "id": "nd7012x",
      "type": "rectangle",
      "x": 70.0,
      "y": 356.0,
      "width": 250,
      "height": 104,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#b2f2bb",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 3
      },
      "seed": 93238,
      "version": 1,
      "versionNonce": 93335,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx7013x",
          "type": "text"
        },
        {
          "id": "ar7019x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false
    },
    {
      "id": "tx7013x",
      "type": "text",
      "x": 103.5,
      "y": 390.5,
      "width": 183,
      "height": 35.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 93432,
      "version": 1,
      "versionNonce": 93529,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "HyDE 增强召回\n权重 0.5",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd7012x",
      "originalText": "HyDE 增强召回\n权重 0.5",
      "lineHeight": 1.25
    },
    {
      "id": "nd7014x",
      "type": "rectangle",
      "x": 450.0,
      "y": 356.0,
      "width": 250,
      "height": 104,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#e5dbff",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "dashed",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 3
      },
      "seed": 93626,
      "version": 1,
      "versionNonce": 93723,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx7015x",
          "type": "text"
        },
        {
          "id": "ar7021x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false
    },
    {
      "id": "tx7015x",
      "type": "text",
      "x": 490.0,
      "y": 390.5,
      "width": 170,
      "height": 35.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 93820,
      "version": 1,
      "versionNonce": 93917,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "空通道降级\n双路全空返空不抛错",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd7014x",
      "originalText": "空通道降级\n双路全空返空不抛错",
      "lineHeight": 1.25
    },
    {
      "id": "nd7016x",
      "type": "rectangle",
      "x": 830.0,
      "y": 356.0,
      "width": 250,
      "height": 104,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#e5dbff",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "dashed",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 3
      },
      "seed": 94014,
      "version": 1,
      "versionNonce": 94111,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx7017x",
          "type": "text"
        },
        {
          "id": "ar7025x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false
    },
    {
      "id": "tx7017x",
      "type": "text",
      "x": 851.0,
      "y": 390.5,
      "width": 208,
      "height": 35.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 94208,
      "version": 1,
      "versionNonce": 94305,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "脏数据与键兜底\n缺块ID使用匿名占位",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd7016x",
      "originalText": "脏数据与键兜底\n缺块ID使用匿名占位",
      "lineHeight": 1.25
    },
    {
      "id": "ar7018x",
      "type": "arrow",
      "x": 324.0,
      "y": 178.0,
      "width": 122.0,
      "height": 0.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 94402,
      "version": 1,
      "versionNonce": 94499,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0,
          0
        ],
        [
          122.0,
          0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd7002x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd7004x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "ar7019x",
      "type": "arrow",
      "x": 305.0,
      "y": 352.0,
      "width": 163.0,
      "height": 126.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 94596,
      "version": 1,
      "versionNonce": 94693,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx7020x",
          "type": "text"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          163.0,
          -126.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd7012x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd7004x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "tx7020x",
      "type": "text",
      "x": 348.0,
      "y": 278.0,
      "width": 77,
      "height": 22,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 94790,
      "version": 1,
      "versionNonce": 94887,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "多起点汇聚",
      "fontSize": 13,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ar7019x",
      "originalText": "多起点汇聚",
      "lineHeight": 1.25
    },
    {
      "id": "ar7021x",
      "type": "arrow",
      "x": 575.0,
      "y": 236.0,
      "width": 0.0,
      "height": 116.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "dashed",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 94984,
      "version": 1,
      "versionNonce": 95081,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx7022x",
          "type": "text"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0,
          0
        ],
        [
          0,
          116.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd7004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd7014x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "tx7022x",
      "type": "text",
      "x": 539.0,
      "y": 283.0,
      "width": 72,
      "height": 22,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 95178,
      "version": 1,
      "versionNonce": 95275,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "单/双路空",
      "fontSize": 13,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ar7021x",
      "originalText": "单/双路空",
      "lineHeight": 1.25
    },
    {
      "id": "ar7023x",
      "type": "arrow",
      "x": 704.0,
      "y": 178.0,
      "width": 122.0,
      "height": 0.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 95372,
      "version": 1,
      "versionNonce": 95469,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx7024x",
          "type": "text"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0,
          0
        ],
        [
          122.0,
          0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd7004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd7006x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "tx7024x",
      "type": "text",
      "x": 720.0,
      "y": 167.0,
      "width": 90,
      "height": 22,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 95566,
      "version": 1,
      "versionNonce": 95663,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "封装加权通道",
      "fontSize": 13,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ar7023x",
      "originalText": "封装加权通道",
      "lineHeight": 1.25
    },
    {
      "id": "ar7025x",
      "type": "arrow",
      "x": 955.0,
      "y": 236.0,
      "width": 0.0,
      "height": 116.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "dashed",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 95760,
      "version": 1,
      "versionNonce": 95857,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx7026x",
          "type": "text"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0,
          0
        ],
        [
          0,
          116.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd7006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd7016x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "tx7026x",
      "type": "text",
      "x": 929.5,
      "y": 283.0,
      "width": 51,
      "height": 22,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 95954,
      "version": 1,
      "versionNonce": 96051,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "键兜底",
      "fontSize": 13,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ar7025x",
      "originalText": "键兜底",
      "lineHeight": 1.25
    },
    {
      "id": "ar7027x",
      "type": "arrow",
      "x": 1084.0,
      "y": 178.0,
      "width": 122.0,
      "height": 0.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 96148,
      "version": 1,
      "versionNonce": 96245,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx7028x",
          "type": "text"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0,
          0
        ],
        [
          122.0,
          0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd7006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd7008x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "tx7028x",
      "type": "text",
      "x": 1124.0,
      "y": 167.0,
      "width": 42,
      "height": 22,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 96342,
      "version": 1,
      "versionNonce": 96439,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "k=60",
      "fontSize": 13,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ar7027x",
      "originalText": "k=60",
      "lineHeight": 1.25
    },
    {
      "id": "ar7029x",
      "type": "arrow",
      "x": 1464.0,
      "y": 178.0,
      "width": 122.0,
      "height": 0.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 96536,
      "version": 1,
      "versionNonce": 96633,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx7030x",
          "type": "text"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0,
          0
        ],
        [
          122.0,
          0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd7008x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd7010x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "tx7030x",
      "type": "text",
      "x": 1496.5,
      "y": 167.0,
      "width": 57,
      "height": 22,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 96730,
      "version": 1,
      "versionNonce": 96827,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "Top-15",
      "fontSize": 13,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ar7029x",
      "originalText": "Top-15",
      "lineHeight": 1.25
    }
  ],
  "appState": {
    "gridSize": null,
    "viewBackgroundColor": "#ffffff"
  },
  "files": {}
}
```
%%
