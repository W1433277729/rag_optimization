---

excalidraw-plugin: parsed
tags: [excalidraw]

---
==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠==


# Excalidraw Data

## Text Elements
BGE-M3 批量双路向量化流程 ^ttnb061001x

输入状态
切片列表与主体名 ^txnb061003x

1. 校验与备份恢复
空切片时读JSON恢复 ^txnb061005x

2. 上下文文本拼装
拼商品/文档/章节/文 ^txnb061007x

3. 批量双路向量化
每批16条攒批推理 ^txnb061009x

4. 长度校验与回写
写入稠密与稀疏向量 ^txnb061011x

输出状态
已向量化切片列表 ^txnb061013x

恢复失败中止
无可用备份抛异常 ^txnb061015x

BGE-M3 向量引擎
1024维稠密 + 稀疏 ^txnb061017x

条数不匹配中止
防错位立即抛异常 ^txnb061019x

add_running ^txnb061021x

无备份 ^txnb061027x

批量推理 ^txnb061029x

长度不匹配 ^txnb061031x

%%
## Drawing
```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "https://github.com/zsviczian/obsidian-excalidraw-plugin/releases/tag/2.0.0",
  "elements": [
    {
      "id": "ttnb061001x",
      "type": "text",
      "x": 40,
      "y": 20,
      "width": 374.4,
      "height": 32.5,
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
      "seed": 285,
      "version": 1,
      "versionNonce": 509,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "text": "BGE-M3 批量双路向量化流程",
      "fontSize": 26,
      "fontFamily": 1,
      "textAlign": "left",
      "verticalAlign": "top",
      "containerId": null,
      "originalText": "BGE-M3 批量双路向量化流程",
      "lineHeight": 1.25
    },
    {
      "id": "ndnb061002x",
      "type": "rectangle",
      "x": 40.0,
      "y": 155.0,
      "width": 195,
      "height": 90,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#fff3bf",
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
      "seed": 422,
      "version": 1,
      "versionNonce": 760,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnb061003x",
          "type": "text"
        },
        {
          "id": "arnb061020x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242454,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061003x",
      "type": "text",
      "x": 50.0,
      "y": 177.5,
      "width": 175,
      "height": 45.0,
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
      "seed": 559,
      "version": 1,
      "versionNonce": 1011,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "text": "输入状态\n切片列表与主体名",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnb061002x",
      "originalText": "输入状态\n切片列表与主体名",
      "lineHeight": 1.25
    },
    {
      "id": "ndnb061004x",
      "type": "ellipse",
      "x": 330.0,
      "y": 150.0,
      "width": 230,
      "height": 100,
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
      "seed": 696,
      "version": 1,
      "versionNonce": 1262,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnb061005x",
          "type": "text"
        },
        {
          "id": "arnb061020x",
          "type": "arrow"
        },
        {
          "id": "arnb061022x",
          "type": "arrow"
        },
        {
          "id": "arnb061026x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242454,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061005x",
      "type": "text",
      "x": 340.0,
      "y": 177.5,
      "width": 210,
      "height": 45.0,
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
      "seed": 833,
      "version": 1,
      "versionNonce": 1513,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "text": "1. 校验与备份恢复\n空切片时读JSON恢复",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnb061004x",
      "originalText": "1. 校验与备份恢复\n空切片时读JSON恢复",
      "lineHeight": 1.25
    },
    {
      "id": "ndnb061006x",
      "type": "ellipse",
      "x": 660.0,
      "y": 150.0,
      "width": 240,
      "height": 100,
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
      "seed": 970,
      "version": 1,
      "versionNonce": 1764,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnb061007x",
          "type": "text"
        },
        {
          "id": "arnb061022x",
          "type": "arrow"
        },
        {
          "id": "arnb061023x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242454,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061007x",
      "type": "text",
      "x": 670.0,
      "y": 177.5,
      "width": 220,
      "height": 45.0,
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
      "seed": 1107,
      "version": 1,
      "versionNonce": 2015,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "text": "2. 上下文文本拼装\n拼商品/文档/章节/文",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnb061006x",
      "originalText": "2. 上下文文本拼装\n拼商品/文档/章节/文",
      "lineHeight": 1.25
    },
    {
      "id": "ndnb061008x",
      "type": "ellipse",
      "x": 1000.0,
      "y": 150.0,
      "width": 235,
      "height": 100,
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
      "seed": 1244,
      "version": 1,
      "versionNonce": 2266,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnb061009x",
          "type": "text"
        },
        {
          "id": "arnb061023x",
          "type": "arrow"
        },
        {
          "id": "arnb061024x",
          "type": "arrow"
        },
        {
          "id": "arnb061028x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242454,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061009x",
      "type": "text",
      "x": 1010.0,
      "y": 177.5,
      "width": 215,
      "height": 45.0,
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
      "seed": 1381,
      "version": 1,
      "versionNonce": 2517,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "text": "3. 批量双路向量化\n每批16条攒批推理",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnb061008x",
      "originalText": "3. 批量双路向量化\n每批16条攒批推理",
      "lineHeight": 1.25
    },
    {
      "id": "ndnb061010x",
      "type": "ellipse",
      "x": 1335.0,
      "y": 150.0,
      "width": 240,
      "height": 100,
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
      "seed": 1518,
      "version": 1,
      "versionNonce": 2768,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnb061011x",
          "type": "text"
        },
        {
          "id": "arnb061024x",
          "type": "arrow"
        },
        {
          "id": "arnb061025x",
          "type": "arrow"
        },
        {
          "id": "arnb061030x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242454,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061011x",
      "type": "text",
      "x": 1345.0,
      "y": 177.5,
      "width": 220,
      "height": 45.0,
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
      "seed": 1655,
      "version": 1,
      "versionNonce": 3019,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "text": "4. 长度校验与回写\n写入稠密与稀疏向量",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnb061010x",
      "originalText": "4. 长度校验与回写\n写入稠密与稀疏向量",
      "lineHeight": 1.25
    },
    {
      "id": "ndnb061012x",
      "type": "rectangle",
      "x": 1675.0,
      "y": 155.0,
      "width": 205,
      "height": 90,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#fff3bf",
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
      "seed": 1792,
      "version": 1,
      "versionNonce": 3270,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnb061013x",
          "type": "text"
        },
        {
          "id": "arnb061025x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242454,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061013x",
      "type": "text",
      "x": 1685.0,
      "y": 177.5,
      "width": 185,
      "height": 45.0,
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
      "seed": 1929,
      "version": 1,
      "versionNonce": 3521,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "text": "输出状态\n已向量化切片列表",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnb061012x",
      "originalText": "输出状态\n已向量化切片列表",
      "lineHeight": 1.25
    },
    {
      "id": "ndnb061014x",
      "type": "ellipse",
      "x": 330.0,
      "y": 385.0,
      "width": 230,
      "height": 100,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#e5dbff",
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
      "seed": 2066,
      "version": 1,
      "versionNonce": 3772,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnb061015x",
          "type": "text"
        },
        {
          "id": "arnb061026x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242454,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061015x",
      "type": "text",
      "x": 340.0,
      "y": 412.5,
      "width": 210,
      "height": 45.0,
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
      "seed": 2203,
      "version": 1,
      "versionNonce": 4023,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "text": "恢复失败中止\n无可用备份抛异常",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnb061014x",
      "originalText": "恢复失败中止\n无可用备份抛异常",
      "lineHeight": 1.25
    },
    {
      "id": "ndnb061016x",
      "type": "rectangle",
      "x": 1000.0,
      "y": 390.0,
      "width": 235,
      "height": 90,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#a5d8ff",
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
      "seed": 2340,
      "version": 1,
      "versionNonce": 4274,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnb061017x",
          "type": "text"
        },
        {
          "id": "arnb061028x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242454,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061017x",
      "type": "text",
      "x": 1010.0,
      "y": 412.5,
      "width": 215,
      "height": 45.0,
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
      "seed": 2477,
      "version": 1,
      "versionNonce": 4525,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "text": "BGE-M3 向量引擎\n1024维稠密 + 稀疏",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnb061016x",
      "originalText": "BGE-M3 向量引擎\n1024维稠密 + 稀疏",
      "lineHeight": 1.25
    },
    {
      "id": "ndnb061018x",
      "type": "ellipse",
      "x": 1335.0,
      "y": 385.0,
      "width": 240,
      "height": 100,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#e5dbff",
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
      "seed": 2614,
      "version": 1,
      "versionNonce": 4776,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnb061019x",
          "type": "text"
        },
        {
          "id": "arnb061030x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242454,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061019x",
      "type": "text",
      "x": 1345.0,
      "y": 412.5,
      "width": 220,
      "height": 45.0,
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
      "seed": 2751,
      "version": 1,
      "versionNonce": 5027,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "text": "条数不匹配中止\n防错位立即抛异常",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnb061018x",
      "originalText": "条数不匹配中止\n防错位立即抛异常",
      "lineHeight": 1.25
    },
    {
      "id": "arnb061020x",
      "type": "arrow",
      "x": 239.0,
      "y": 200.0,
      "width": 87.0,
      "height": 0,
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
      "seed": 2888,
      "version": 1,
      "versionNonce": 5278,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnb061021x",
          "type": "text"
        }
      ],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          87.0,
          0.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnb061002x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnb061004x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txnb061021x",
      "type": "text",
      "x": 202.25,
      "y": 190.62,
      "width": 160.5,
      "height": 18.75,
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
      "seed": 3025,
      "version": 1,
      "versionNonce": 5529,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "text": "add_running",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnb061020x",
      "originalText": "add_running",
      "lineHeight": 1.25
    },
    {
      "id": "arnb061022x",
      "type": "arrow",
      "x": 564.0,
      "y": 200.0,
      "width": 92.0,
      "height": 0,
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
      "seed": 3162,
      "version": 1,
      "versionNonce": 5780,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          92.0,
          0.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnb061004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnb061006x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "arnb061023x",
      "type": "arrow",
      "x": 904.0,
      "y": 200.0,
      "width": 92.0,
      "height": 0,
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
      "seed": 3299,
      "version": 1,
      "versionNonce": 6031,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          92.0,
          0.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnb061006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnb061008x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "arnb061024x",
      "type": "arrow",
      "x": 1239.0,
      "y": 200.0,
      "width": 92.0,
      "height": 0,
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
      "seed": 3436,
      "version": 1,
      "versionNonce": 6282,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          92.0,
          0.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnb061008x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnb061010x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "arnb061025x",
      "type": "arrow",
      "x": 1579.0,
      "y": 200.0,
      "width": 92.0,
      "height": 0,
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
      "seed": 3573,
      "version": 1,
      "versionNonce": 6533,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          92.0,
          0.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnb061010x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnb061012x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "arnb061026x",
      "type": "arrow",
      "x": 445.0,
      "y": 254.0,
      "width": 0,
      "height": 127.0,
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
      "seed": 3710,
      "version": 1,
      "versionNonce": 6784,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnb061027x",
          "type": "text"
        }
      ],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          0.0,
          127.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnb061004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnb061014x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txnb061027x",
      "type": "text",
      "x": 418.75,
      "y": 308.12,
      "width": 52.5,
      "height": 18.75,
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
      "seed": 3847,
      "version": 1,
      "versionNonce": 7035,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "text": "无备份",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnb061026x",
      "originalText": "无备份",
      "lineHeight": 1.25
    },
    {
      "id": "arnb061028x",
      "type": "arrow",
      "x": 1117.5,
      "y": 254.0,
      "width": 0,
      "height": 132.0,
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
      "seed": 3984,
      "version": 1,
      "versionNonce": 7286,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnb061029x",
          "type": "text"
        }
      ],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          0.0,
          132.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnb061008x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnb061016x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txnb061029x",
      "type": "text",
      "x": 1084.5,
      "y": 310.62,
      "width": 66.0,
      "height": 18.75,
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
      "seed": 4121,
      "version": 1,
      "versionNonce": 7537,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "text": "批量推理",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnb061028x",
      "originalText": "批量推理",
      "lineHeight": 1.25
    },
    {
      "id": "arnb061030x",
      "type": "arrow",
      "x": 1455.0,
      "y": 254.0,
      "width": 0,
      "height": 127.0,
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
      "seed": 4258,
      "version": 1,
      "versionNonce": 7788,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnb061031x",
          "type": "text"
        }
      ],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          0.0,
          127.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnb061010x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnb061018x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txnb061031x",
      "type": "text",
      "x": 1415.25,
      "y": 308.12,
      "width": 79.5,
      "height": 18.75,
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
      "seed": 4395,
      "version": 1,
      "versionNonce": 8039,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242454,
      "link": null,
      "locked": false,
      "text": "长度不匹配",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnb061030x",
      "originalText": "长度不匹配",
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
