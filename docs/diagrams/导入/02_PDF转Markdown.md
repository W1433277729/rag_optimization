---

excalidraw-plugin: parsed
tags: [excalidraw]

---
==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠==


# Excalidraw Data

## Text Elements
PDF 转 Markdown 流程 (MinerU) ^ttnp021001x

输入状态
PDF路径与输出目录 ^txnp021003x

1. 校验与目录准备
缺省落项目output ^txnp021005x

2. 申请与上传
获取预签名并PUT ^txnp021007x

3. 轮询解析状态
每3s查状态(限600s) ^txnp021009x

4. 下载解压选MD
按优先级选取文件 ^txnp021011x

输出状态
MD路径与完成标记 ^txnp021013x

参数或配置缺失
抛 ValueError 中止 ^txnp021015x

MinerU 云端服务
Batch接口与对象存储 ^txnp021017x

轮询重试与报错
5xx重试/超时抛错 ^txnp021019x

下载解压异常
无MD文件抛异常 ^txnp021021x

add_running ^atnp021023x

batch_id ^atnp021026x

full_zip_url ^atnp021028x

重命名{stem}.md ^atnp021030x

校验失败 ^atnp021032x

申请/上传 ^atnp021034x

5xx / 超时 ^atnp021036x

解压失败 ^atnp021038x

%%
## Drawing
```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "https://github.com/zsviczian/obsidian-excalidraw-plugin/releases/tag/2.0.0",
  "elements": [
    {
      "id": "ttnp021001x",
      "type": "text",
      "x": 40,
      "y": 20,
      "width": 792.79,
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
      "seed": 776616791,
      "version": 1,
      "versionNonce": 596014769,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "PDF 转 Markdown 流程 (MinerU)",
      "fontSize": 26,
      "fontFamily": 1,
      "textAlign": "left",
      "verticalAlign": "top",
      "containerId": null,
      "originalText": "PDF 转 Markdown 流程 (MinerU)",
      "lineHeight": 1.25
    },
    {
      "id": "ndnp021002x",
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
      "seed": 305075314,
      "version": 1,
      "versionNonce": 281260093,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnp021003x",
          "type": "text"
        },
        {
          "id": "arnp021022x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnp021003x",
      "type": "text",
      "x": 52.83,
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
      "seed": 183034306,
      "version": 1,
      "versionNonce": 345526794,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "输入状态\nPDF路径与输出目录",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnp021002x",
      "originalText": "输入状态\nPDF路径与输出目录",
      "lineHeight": 1.25
    },
    {
      "id": "ndnp021004x",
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
      "seed": 798452728,
      "version": 1,
      "versionNonce": 761190907,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnp021005x",
          "type": "text"
        },
        {
          "id": "arnp021022x",
          "type": "arrow"
        },
        {
          "id": "arnp021024x",
          "type": "arrow"
        },
        {
          "id": "arnp021031x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnp021005x",
      "type": "text",
      "x": 338.0,
      "y": 180.0,
      "width": 214,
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
      "seed": 882996632,
      "version": 1,
      "versionNonce": 768159549,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "1. 校验与目录准备\n缺省落项目output",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnp021004x",
      "originalText": "1. 校验与目录准备\n缺省落项目output",
      "lineHeight": 1.25
    },
    {
      "id": "ndnp021006x",
      "type": "ellipse",
      "x": 660,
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
      "seed": 832866656,
      "version": 1,
      "versionNonce": 545171105,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnp021007x",
          "type": "text"
        },
        {
          "id": "arnp021024x",
          "type": "arrow"
        },
        {
          "id": "arnp021025x",
          "type": "arrow"
        },
        {
          "id": "arnp021033x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnp021007x",
      "type": "text",
      "x": 668.0,
      "y": 180.0,
      "width": 219,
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
      "seed": 613200402,
      "version": 1,
      "versionNonce": 504620688,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "2. 申请与上传\n获取预签名并PUT",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnp021006x",
      "originalText": "2. 申请与上传\n获取预签名并PUT",
      "lineHeight": 1.25
    },
    {
      "id": "ndnp021008x",
      "type": "ellipse",
      "x": 995,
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
      "seed": 573923396,
      "version": 1,
      "versionNonce": 562172157,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnp021009x",
          "type": "text"
        },
        {
          "id": "arnp021025x",
          "type": "arrow"
        },
        {
          "id": "arnp021027x",
          "type": "arrow"
        },
        {
          "id": "arnp021035x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnp021009x",
      "type": "text",
      "x": 1028.84,
      "y": 180.0,
      "width": 167.33,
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
      "seed": 826296712,
      "version": 1,
      "versionNonce": 277052906,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "3. 轮询解析状态\n每3s查状态(限600s)",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnp021008x",
      "originalText": "3. 轮询解析状态\n每3s查状态(限600s)",
      "lineHeight": 1.25
    },
    {
      "id": "ndnp021010x",
      "type": "ellipse",
      "x": 1330,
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
      "seed": 409078014,
      "version": 1,
      "versionNonce": 670921945,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnp021011x",
          "type": "text"
        },
        {
          "id": "arnp021027x",
          "type": "arrow"
        },
        {
          "id": "arnp021029x",
          "type": "arrow"
        },
        {
          "id": "arnp021037x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnp021011x",
      "type": "text",
      "x": 1352.56,
      "y": 180.0,
      "width": 194.88,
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
      "seed": 366909180,
      "version": 1,
      "versionNonce": 593999373,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "4. 下载解压选MD\n按优先级选取文件",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnp021010x",
      "originalText": "4. 下载解压选MD\n按优先级选取文件",
      "lineHeight": 1.25
    },
    {
      "id": "ndnp021012x",
      "type": "rectangle",
      "x": 1670,
      "y": 155,
      "width": 210,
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
      "seed": 444905091,
      "version": 1,
      "versionNonce": 302278570,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnp021013x",
          "type": "text"
        },
        {
          "id": "arnp021029x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnp021013x",
      "type": "text",
      "x": 1680.92,
      "y": 180.0,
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
      "seed": 162011155,
      "version": 1,
      "versionNonce": 320806606,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "输出状态\nMD路径与完成标记",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnp021012x",
      "originalText": "输出状态\nMD路径与完成标记",
      "lineHeight": 1.25
    },
    {
      "id": "ndnp021014x",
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
      "seed": 418600758,
      "version": 1,
      "versionNonce": 838089044,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnp021015x",
          "type": "text"
        },
        {
          "id": "arnp021031x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnp021015x",
      "type": "text",
      "x": 363.35,
      "y": 415.0,
      "width": 163.3,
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
      "seed": 215931370,
      "version": 1,
      "versionNonce": 350134656,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "参数或配置缺失\n抛 ValueError 中止",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnp021014x",
      "originalText": "参数或配置缺失\n抛 ValueError 中止",
      "lineHeight": 1.25
    },
    {
      "id": "ndnp021016x",
      "type": "rectangle",
      "x": 660,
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
      "seed": 524582961,
      "version": 1,
      "versionNonce": 347955211,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnp021017x",
          "type": "text"
        },
        {
          "id": "arnp021033x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnp021017x",
      "type": "text",
      "x": 695.85,
      "y": 415.0,
      "width": 163.3,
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
      "seed": 496616654,
      "version": 1,
      "versionNonce": 267624864,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "MinerU 云端服务\nBatch接口与对象存储",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnp021016x",
      "originalText": "MinerU 云端服务\nBatch接口与对象存储",
      "lineHeight": 1.25
    },
    {
      "id": "ndnp021018x",
      "type": "ellipse",
      "x": 995,
      "y": 385,
      "width": 235,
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
      "seed": 86658478,
      "version": 1,
      "versionNonce": 660765557,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnp021019x",
          "type": "text"
        },
        {
          "id": "arnp021035x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnp021019x",
      "type": "text",
      "x": 1003.0,
      "y": 415.0,
      "width": 219,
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
      "seed": 210986487,
      "version": 1,
      "versionNonce": 808191435,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "轮询重试与报错\n5xx重试/超时抛错",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnp021018x",
      "originalText": "轮询重试与报错\n5xx重试/超时抛错",
      "lineHeight": 1.25
    },
    {
      "id": "ndnp021020x",
      "type": "ellipse",
      "x": 1330,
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
      "seed": 239268329,
      "version": 1,
      "versionNonce": 309853883,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnp021021x",
          "type": "text"
        },
        {
          "id": "arnp021037x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnp021021x",
      "type": "text",
      "x": 1360.96,
      "y": 415.0,
      "width": 178.08,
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
      "seed": 437671996,
      "version": 1,
      "versionNonce": 573459414,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "下载解压异常\n无MD文件抛异常",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnp021020x",
      "originalText": "下载解压异常\n无MD文件抛异常",
      "lineHeight": 1.25
    },
    {
      "id": "arnp021022x",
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
      "seed": 122788638,
      "version": 1,
      "versionNonce": 885752844,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnp021023x",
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
        "elementId": "ndnp021002x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnp021004x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnp021023x",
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
      "seed": 144945445,
      "version": 1,
      "versionNonce": 509989863,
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
      "containerId": "arnp021022x",
      "originalText": "add_running",
      "lineHeight": 1.25
    },
    {
      "id": "arnp021024x",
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
      "seed": 620880712,
      "version": 1,
      "versionNonce": 552916247,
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
        "elementId": "ndnp021004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnp021006x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "arnp021025x",
      "type": "arrow",
      "x": 899.0,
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
      "seed": 412872272,
      "version": 1,
      "versionNonce": 659102936,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnp021026x",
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
          92.0,
          0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnp021006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnp021008x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnp021026x",
      "type": "text",
      "x": 912.07,
      "y": 191.25,
      "width": 65.86,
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
      "seed": 50796111,
      "version": 1,
      "versionNonce": 52064902,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "batch_id",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnp021025x",
      "originalText": "batch_id",
      "lineHeight": 1.25
    },
    {
      "id": "arnp021027x",
      "type": "arrow",
      "x": 1234.0,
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
      "seed": 197274762,
      "version": 1,
      "versionNonce": 699357303,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnp021028x",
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
          92.0,
          0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnp021008x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnp021010x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnp021028x",
      "type": "text",
      "x": 1230.61,
      "y": 191.25,
      "width": 98.78,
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
      "seed": 730368488,
      "version": 1,
      "versionNonce": 410377988,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "full_zip_url",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnp021027x",
      "originalText": "full_zip_url",
      "lineHeight": 1.25
    },
    {
      "id": "arnp021029x",
      "type": "arrow",
      "x": 1574.0,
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
      "seed": 531118135,
      "version": 1,
      "versionNonce": 265754510,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnp021030x",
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
          92.0,
          0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnp021010x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnp021012x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnp021030x",
      "type": "text",
      "x": 1560.9,
      "y": 191.25,
      "width": 118.19,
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
      "seed": 619745174,
      "version": 1,
      "versionNonce": 171224492,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "重命名{stem}.md",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnp021029x",
      "originalText": "重命名{stem}.md",
      "lineHeight": 1.25
    },
    {
      "id": "arnp021031x",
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
      "seed": 152420422,
      "version": 1,
      "versionNonce": 805663880,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnp021032x",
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
        "elementId": "ndnp021004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnp021014x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnp021032x",
      "type": "text",
      "x": 415.6,
      "y": 308.75,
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
      "seed": 332896680,
      "version": 1,
      "versionNonce": 280228271,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "校验失败",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnp021031x",
      "originalText": "校验失败",
      "lineHeight": 1.25
    },
    {
      "id": "arnp021033x",
      "type": "arrow",
      "x": 777.5,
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
      "seed": 687551419,
      "version": 1,
      "versionNonce": 4293102,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnp021034x",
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
        "elementId": "ndnp021006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnp021016x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnp021034x",
      "type": "text",
      "x": 743.99,
      "y": 311.25,
      "width": 67.03,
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
      "seed": 833511941,
      "version": 1,
      "versionNonce": 433070490,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "申请/上传",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnp021033x",
      "originalText": "申请/上传",
      "lineHeight": 1.25
    },
    {
      "id": "arnp021035x",
      "type": "arrow",
      "x": 1112.5,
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
      "seed": 763556356,
      "version": 1,
      "versionNonce": 811716456,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnp021036x",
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
        "elementId": "ndnp021008x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnp021018x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnp021036x",
      "type": "text",
      "x": 1073.11,
      "y": 308.75,
      "width": 78.79,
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
      "seed": 725001480,
      "version": 1,
      "versionNonce": 852700497,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "5xx / 超时",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnp021035x",
      "originalText": "5xx / 超时",
      "lineHeight": 1.25
    },
    {
      "id": "arnp021037x",
      "type": "arrow",
      "x": 1450.0,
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
      "seed": 601050106,
      "version": 1,
      "versionNonce": 898776171,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnp021038x",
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
        "elementId": "ndnp021010x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnp021020x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnp021038x",
      "type": "text",
      "x": 1420.6,
      "y": 308.75,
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
      "seed": 873161678,
      "version": 1,
      "versionNonce": 107270764,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "解压失败",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnp021037x",
      "originalText": "解压失败",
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
