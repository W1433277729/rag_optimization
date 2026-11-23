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
每批16条并发推理 ^txnb061009x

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

add_running ^atnb061021x

无备份 ^atnb061027x

批量推理 ^atnb061029x

长度不匹配 ^atnb061031x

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
      "width": 1000.27,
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
      "seed": 762961518,
      "version": 1,
      "versionNonce": 131035189,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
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
      "x": 40,
      "y": 155,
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
      "seed": 737558943,
      "version": 1,
      "versionNonce": 442375769,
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
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061003x",
      "type": "text",
      "x": 48.0,
      "y": 180.0,
      "width": 179,
      "height": 40.0,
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
      "seed": 587735979,
      "version": 1,
      "versionNonce": 139030942,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "输入状态\n切片列表与主体名",
      "fontSize": 16,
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
      "x": 330,
      "y": 150,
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
      "seed": 473082433,
      "version": 1,
      "versionNonce": 99111044,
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
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061005x",
      "type": "text",
      "x": 338.82,
      "y": 180.0,
      "width": 212.35,
      "height": 40.0,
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
      "seed": 673721503,
      "version": 1,
      "versionNonce": 284398542,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "1. 校验与备份恢复\n空切片时读JSON恢复",
      "fontSize": 16,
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
      "x": 660,
      "y": 150,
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
      "seed": 424976371,
      "version": 1,
      "versionNonce": 469513885,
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
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061007x",
      "type": "text",
      "x": 680.54,
      "y": 180.0,
      "width": 198.91,
      "height": 40.0,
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
      "seed": 548229288,
      "version": 1,
      "versionNonce": 70080487,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "2. 上下文文本拼装\n拼商品/文档/章节/文",
      "fontSize": 16,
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
      "x": 1000,
      "y": 150,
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
      "seed": 338433185,
      "version": 1,
      "versionNonce": 256694376,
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
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061009x",
      "type": "text",
      "x": 1028.12,
      "y": 180.0,
      "width": 178.75,
      "height": 40.0,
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
      "seed": 195868828,
      "version": 1,
      "versionNonce": 579629771,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "3. 批量双路向量化\n每批16条并发推理",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnb061008x",
      "originalText": "3. 批量双路向量化\n每批16条并发推理",
      "lineHeight": 1.25
    },
    {
      "id": "ndnb061010x",
      "type": "ellipse",
      "x": 1335,
      "y": 150,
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
      "seed": 20133811,
      "version": 1,
      "versionNonce": 675731772,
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
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061011x",
      "type": "text",
      "x": 1343.0,
      "y": 180.0,
      "width": 224,
      "height": 40.0,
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
      "seed": 195044032,
      "version": 1,
      "versionNonce": 567230016,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "4. 长度校验与回写\n写入稠密与稀疏向量",
      "fontSize": 16,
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
      "x": 1675,
      "y": 155,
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
      "seed": 619949384,
      "version": 1,
      "versionNonce": 28268435,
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
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061013x",
      "type": "text",
      "x": 1692.83,
      "y": 180.0,
      "width": 169.34,
      "height": 40.0,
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
      "seed": 100087689,
      "version": 1,
      "versionNonce": 846579474,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "输出状态\n已向量化切片列表",
      "fontSize": 16,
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
      "x": 330,
      "y": 385,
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
      "seed": 103218520,
      "version": 1,
      "versionNonce": 676370583,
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
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061015x",
      "type": "text",
      "x": 345.55,
      "y": 415.0,
      "width": 198.91,
      "height": 40.0,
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
      "seed": 781372376,
      "version": 1,
      "versionNonce": 366752896,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "恢复失败中止\n无可用备份抛异常",
      "fontSize": 16,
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
      "x": 1000,
      "y": 390,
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
      "seed": 808849809,
      "version": 1,
      "versionNonce": 329255515,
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
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061017x",
      "type": "text",
      "x": 1023.42,
      "y": 415.0,
      "width": 188.16,
      "height": 40.0,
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
      "seed": 886202150,
      "version": 1,
      "versionNonce": 655441067,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "BGE-M3 向量引擎\n1024维稠密 + 稀疏",
      "fontSize": 16,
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
      "x": 1335,
      "y": 385,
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
      "seed": 55649094,
      "version": 1,
      "versionNonce": 36014687,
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
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnb061019x",
      "type": "text",
      "x": 1378.06,
      "y": 415.0,
      "width": 153.89,
      "height": 40.0,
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
      "seed": 345066490,
      "version": 1,
      "versionNonce": 207356692,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "条数不匹配中止\n防错位立即抛异常",
      "fontSize": 16,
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
      "seed": 115018334,
      "version": 1,
      "versionNonce": 381376748,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnb061021x",
          "type": "text"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          87.0,
          0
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
      "id": "atnb061021x",
      "type": "text",
      "x": 237.22,
      "y": 191.25,
      "width": 90.55,
      "height": 17.5,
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
      "seed": 848704354,
      "version": 1,
      "versionNonce": 34861910,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "add_running",
      "fontSize": 14,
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
      "seed": 23909326,
      "version": 1,
      "versionNonce": 311950047,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          92.0,
          0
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
      "seed": 737038484,
      "version": 1,
      "versionNonce": 704772184,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          92.0,
          0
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
      "seed": 140604389,
      "version": 1,
      "versionNonce": 631089345,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          92.0,
          0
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
      "seed": 142795533,
      "version": 1,
      "versionNonce": 431916016,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          92.0,
          0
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
      "seed": 593889994,
      "version": 1,
      "versionNonce": 99976089,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnb061027x",
          "type": "text"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          0,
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
      "id": "atnb061027x",
      "type": "text",
      "x": 422.95,
      "y": 308.75,
      "width": 44.1,
      "height": 17.5,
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
      "seed": 58471030,
      "version": 1,
      "versionNonce": 15513270,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "无备份",
      "fontSize": 14,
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
      "seed": 487009080,
      "version": 1,
      "versionNonce": 223767668,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnb061029x",
          "type": "text"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          0,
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
      "id": "atnb061029x",
      "type": "text",
      "x": 1088.1,
      "y": 311.25,
      "width": 58.8,
      "height": 17.5,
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
      "seed": 283192881,
      "version": 1,
      "versionNonce": 5290881,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "批量推理",
      "fontSize": 14,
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
      "seed": 763189589,
      "version": 1,
      "versionNonce": 874598088,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnb061031x",
          "type": "text"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          0,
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
      "id": "atnb061031x",
      "type": "text",
      "x": 1418.25,
      "y": 308.75,
      "width": 73.5,
      "height": 17.5,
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
      "seed": 641326238,
      "version": 1,
      "versionNonce": 429034362,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "长度不匹配",
      "fontSize": 14,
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
