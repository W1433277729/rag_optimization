---

excalidraw-plugin: parsed
tags: [excalidraw]

---
==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠==


# Excalidraw Data

## Text Elements
切片入库与无空窗热切换流程 ^ttnm071001x

输入状态
向量切片与治理字段 ^txnm071003x

1. 校验与表核验
角色截断16/建双索引 ^txnm071005x

2. 热切(1/4) 插新
写入激活切片并刷盘 ^txnm071007x

3. 热切(2/4) 删旧
删旧向量与旧父块 ^txnm071009x

4. 热切(3/4) 改版
更新文档版本注册表 ^txnm071011x

5. 热切(4/4) 清缓
无条件清租户缓存 ^txnm071013x

输出状态
入库版本与完成状态 ^txnm071015x

Schema 校验拦截
不兼容时抛错提示 ^txnm071017x

Milvus 切片集合
HNSW + 稀疏双索引 ^txnm071019x

刷盘失败保护
跳过删旧防检索空窗 ^txnm071021x

MongoDB 文档库
父块清理与版本表 ^txnm071023x

语义缓存底座
按租户失效防脏读 ^txnm071025x

add_running ^atnm071027x

flush=True ^atnm071030x

不兼容 ^atnm071035x

insert+flush ^atnm071037x

flush=False ^atnm071039x

仍执行清缓存 ^atnm071041x

更新注册表 ^atnm071043x

失效租户缓存 ^atnm071045x

%%
## Drawing
```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "https://github.com/zsviczian/obsidian-excalidraw-plugin/releases/tag/2.0.0",
  "elements": [
    {
      "id": "ttnm071001x",
      "type": "text",
      "x": 40,
      "y": 20,
      "width": 858.31,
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
      "seed": 606223992,
      "version": 1,
      "versionNonce": 70756129,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "切片入库与无空窗热切换流程",
      "fontSize": 26,
      "fontFamily": 1,
      "textAlign": "left",
      "verticalAlign": "top",
      "containerId": null,
      "originalText": "切片入库与无空窗热切换流程",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071002x",
      "type": "rectangle",
      "x": 40,
      "y": 155,
      "width": 200,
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
      "seed": 266405429,
      "version": 1,
      "versionNonce": 486495806,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071003x",
          "type": "text"
        },
        {
          "id": "arnm071026x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071003x",
      "type": "text",
      "x": 48.0,
      "y": 180.0,
      "width": 184,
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
      "seed": 496653408,
      "version": 1,
      "versionNonce": 47536755,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "输入状态\n向量切片与治理字段",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071002x",
      "originalText": "输入状态\n向量切片与治理字段",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071004x",
      "type": "ellipse",
      "x": 335,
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
      "seed": 136256235,
      "version": 1,
      "versionNonce": 552958300,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071005x",
          "type": "text"
        },
        {
          "id": "arnm071026x",
          "type": "arrow"
        },
        {
          "id": "arnm071028x",
          "type": "arrow"
        },
        {
          "id": "arnm071034x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071005x",
      "type": "text",
      "x": 358.75,
      "y": 180.0,
      "width": 187.49,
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
      "seed": 872829655,
      "version": 1,
      "versionNonce": 333280239,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "1. 校验与表核验\n角色截断16/建双索引",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071004x",
      "originalText": "1. 校验与表核验\n角色截断16/建双索引",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071006x",
      "type": "ellipse",
      "x": 665,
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
      "seed": 721049102,
      "version": 1,
      "versionNonce": 752302649,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071007x",
          "type": "text"
        },
        {
          "id": "arnm071028x",
          "type": "arrow"
        },
        {
          "id": "arnm071029x",
          "type": "arrow"
        },
        {
          "id": "arnm071036x",
          "type": "arrow"
        },
        {
          "id": "arnm071038x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071007x",
      "type": "text",
      "x": 673.0,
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
      "seed": 522203002,
      "version": 1,
      "versionNonce": 519625286,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "2. 热切(1/4) 插新\n写入激活切片并刷盘",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071006x",
      "originalText": "2. 热切(1/4) 插新\n写入激活切片并刷盘",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071008x",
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
      "seed": 810810990,
      "version": 1,
      "versionNonce": 374857950,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071009x",
          "type": "text"
        },
        {
          "id": "arnm071029x",
          "type": "arrow"
        },
        {
          "id": "arnm071031x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071009x",
      "type": "text",
      "x": 1016.37,
      "y": 180.0,
      "width": 202.27,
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
      "seed": 676665554,
      "version": 1,
      "versionNonce": 897053280,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "3. 热切(2/4) 删旧\n删旧向量与旧父块",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071008x",
      "originalText": "3. 热切(2/4) 删旧\n删旧向量与旧父块",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071010x",
      "type": "ellipse",
      "x": 1330,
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
      "seed": 649413332,
      "version": 1,
      "versionNonce": 654976938,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071011x",
          "type": "text"
        },
        {
          "id": "arnm071031x",
          "type": "arrow"
        },
        {
          "id": "arnm071032x",
          "type": "arrow"
        },
        {
          "id": "arnm071042x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071011x",
      "type": "text",
      "x": 1338.0,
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
      "seed": 632341032,
      "version": 1,
      "versionNonce": 225708897,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "4. 热切(3/4) 改版\n更新文档版本注册表",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071010x",
      "originalText": "4. 热切(3/4) 改版\n更新文档版本注册表",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071012x",
      "type": "ellipse",
      "x": 1660,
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
      "seed": 250538520,
      "version": 1,
      "versionNonce": 895058865,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071013x",
          "type": "text"
        },
        {
          "id": "arnm071032x",
          "type": "arrow"
        },
        {
          "id": "arnm071033x",
          "type": "arrow"
        },
        {
          "id": "arnm071040x",
          "type": "arrow"
        },
        {
          "id": "arnm071044x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071013x",
      "type": "text",
      "x": 1676.37,
      "y": 180.0,
      "width": 202.27,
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
      "seed": 726557015,
      "version": 1,
      "versionNonce": 801720269,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "5. 热切(4/4) 清缓\n无条件清租户缓存",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071012x",
      "originalText": "5. 热切(4/4) 清缓\n无条件清租户缓存",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071014x",
      "type": "rectangle",
      "x": 1990,
      "y": 155,
      "width": 200,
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
      "seed": 117744014,
      "version": 1,
      "versionNonce": 148469000,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071015x",
          "type": "text"
        },
        {
          "id": "arnm071033x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071015x",
      "type": "text",
      "x": 2010.03,
      "y": 180.0,
      "width": 159.94,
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
      "seed": 367171068,
      "version": 1,
      "versionNonce": 684638794,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "输出状态\n入库版本与完成状态",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071014x",
      "originalText": "输出状态\n入库版本与完成状态",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071016x",
      "type": "ellipse",
      "x": 335,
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
      "seed": 86197154,
      "version": 1,
      "versionNonce": 170243704,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071017x",
          "type": "text"
        },
        {
          "id": "arnm071034x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071017x",
      "type": "text",
      "x": 357.75,
      "y": 415.0,
      "width": 189.5,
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
      "seed": 802599840,
      "version": 1,
      "versionNonce": 372234160,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "Schema 校验拦截\n不兼容时抛错提示",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071016x",
      "originalText": "Schema 校验拦截\n不兼容时抛错提示",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071018x",
      "type": "rectangle",
      "x": 665,
      "y": 390,
      "width": 240,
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
      "seed": 357837442,
      "version": 1,
      "versionNonce": 58956962,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071019x",
          "type": "text"
        },
        {
          "id": "arnm071036x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071019x",
      "type": "text",
      "x": 676.81,
      "y": 415.0,
      "width": 216.38,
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
      "seed": 743635009,
      "version": 1,
      "versionNonce": 580751742,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "Milvus 切片集合\nHNSW + 稀疏双索引",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071018x",
      "originalText": "Milvus 切片集合\nHNSW + 稀疏双索引",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071020x",
      "type": "ellipse",
      "x": 1000,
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
      "seed": 422934480,
      "version": 1,
      "versionNonce": 468057149,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071021x",
          "type": "text"
        },
        {
          "id": "arnm071038x",
          "type": "arrow"
        },
        {
          "id": "arnm071040x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071021x",
      "type": "text",
      "x": 1032.49,
      "y": 415.0,
      "width": 170.02,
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
      "seed": 509395111,
      "version": 1,
      "versionNonce": 696556551,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "刷盘失败保护\n跳过删旧防检索空窗",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071020x",
      "originalText": "刷盘失败保护\n跳过删旧防检索空窗",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071022x",
      "type": "rectangle",
      "x": 1330,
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
      "seed": 430379544,
      "version": 1,
      "versionNonce": 156832256,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071023x",
          "type": "text"
        },
        {
          "id": "arnm071042x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071023x",
      "type": "text",
      "x": 1348.05,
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
      "seed": 141433285,
      "version": 1,
      "versionNonce": 10996650,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "MongoDB 文档库\n父块清理与版本表",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071022x",
      "originalText": "MongoDB 文档库\n父块清理与版本表",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071024x",
      "type": "rectangle",
      "x": 1660,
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
      "seed": 872998042,
      "version": 1,
      "versionNonce": 385700126,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071025x",
          "type": "text"
        },
        {
          "id": "arnm071044x",
          "type": "arrow"
        }
      ],
      "updated": 1732300000000,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071025x",
      "type": "text",
      "x": 1682.75,
      "y": 415.0,
      "width": 189.5,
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
      "seed": 662698027,
      "version": 1,
      "versionNonce": 499833434,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "语义缓存底座\n按租户失效防脏读",
      "fontSize": 16,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071024x",
      "originalText": "语义缓存底座\n按租户失效防脏读",
      "lineHeight": 1.25
    },
    {
      "id": "arnm071026x",
      "type": "arrow",
      "x": 244.0,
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
      "seed": 484313030,
      "version": 1,
      "versionNonce": 796288182,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnm071027x",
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
        "elementId": "ndnm071002x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnm071004x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnm071027x",
      "type": "text",
      "x": 242.22,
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
      "seed": 556732899,
      "version": 1,
      "versionNonce": 258095937,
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
      "containerId": "arnm071026x",
      "originalText": "add_running",
      "lineHeight": 1.25
    },
    {
      "id": "arnm071028x",
      "type": "arrow",
      "x": 574.0,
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
      "seed": 620700835,
      "version": 1,
      "versionNonce": 55610877,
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
          87.0,
          0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnm071004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnm071006x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "arnm071029x",
      "type": "arrow",
      "x": 909.0,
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
      "seed": 604112805,
      "version": 1,
      "versionNonce": 305682063,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnm071030x",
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
        "elementId": "ndnm071006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnm071008x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnm071030x",
      "type": "text",
      "x": 911.34,
      "y": 191.25,
      "width": 82.32,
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
      "seed": 877176651,
      "version": 1,
      "versionNonce": 479667293,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "flush=True",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnm071029x",
      "originalText": "flush=True",
      "lineHeight": 1.25
    },
    {
      "id": "arnm071031x",
      "type": "arrow",
      "x": 1239.0,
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
      "seed": 463348552,
      "version": 1,
      "versionNonce": 266184092,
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
          87.0,
          0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnm071008x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnm071010x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "arnm071032x",
      "type": "arrow",
      "x": 1569.0,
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
      "seed": 162415571,
      "version": 1,
      "versionNonce": 332626403,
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
          87.0,
          0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnm071010x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnm071012x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "arnm071033x",
      "type": "arrow",
      "x": 1899.0,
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
      "seed": 282123095,
      "version": 1,
      "versionNonce": 73995115,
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
          87.0,
          0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnm071012x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnm071014x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "arnm071034x",
      "type": "arrow",
      "x": 452.5,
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
      "seed": 400315824,
      "version": 1,
      "versionNonce": 33877084,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnm071035x",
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
        "elementId": "ndnm071004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnm071016x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnm071035x",
      "type": "text",
      "x": 430.45,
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
      "seed": 632137873,
      "version": 1,
      "versionNonce": 418238236,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "不兼容",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnm071034x",
      "originalText": "不兼容",
      "lineHeight": 1.25
    },
    {
      "id": "arnm071036x",
      "type": "arrow",
      "x": 785.0,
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
      "seed": 209957169,
      "version": 1,
      "versionNonce": 684028055,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnm071037x",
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
        "elementId": "ndnm071006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnm071018x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnm071037x",
      "type": "text",
      "x": 735.61,
      "y": 311.25,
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
      "seed": 161681770,
      "version": 1,
      "versionNonce": 172843576,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "insert+flush",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnm071036x",
      "originalText": "insert+flush",
      "lineHeight": 1.25
    },
    {
      "id": "arnm071038x",
      "type": "arrow",
      "x": 785.0,
      "y": 254.0,
      "width": 332.5,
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
      "seed": 110035617,
      "version": 1,
      "versionNonce": 45704344,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnm071039x",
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
          50.0,
          61.0
        ],
        [
          332.5,
          61.0
        ],
        [
          332.5,
          127.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnm071006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnm071020x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnm071039x",
      "type": "text",
      "x": 930.98,
      "y": 306.25,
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
      "seed": 577037890,
      "version": 1,
      "versionNonce": 407003559,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "flush=False",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnm071038x",
      "originalText": "flush=False",
      "lineHeight": 1.25
    },
    {
      "id": "arnm071040x",
      "type": "arrow",
      "x": 1239.0,
      "y": 435.0,
      "width": 538.5,
      "height": 281.0,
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
      "seed": 188230776,
      "version": 1,
      "versionNonce": 584234828,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnm071041x",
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
          36.0,
          0.0
        ],
        [
          36.0,
          100.0
        ],
        [
          361.0,
          100.0
        ],
        [
          361.0,
          -120.0
        ],
        [
          501.0,
          -120.0
        ],
        [
          538.5,
          -181.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnm071020x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnm071012x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnm071041x",
      "type": "text",
      "x": 1393.4,
      "y": 526.25,
      "width": 88.2,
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
      "seed": 673770709,
      "version": 1,
      "versionNonce": 406284455,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "仍执行清缓存",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnm071040x",
      "originalText": "仍执行清缓存",
      "lineHeight": 1.25
    },
    {
      "id": "arnm071042x",
      "type": "arrow",
      "x": 1447.5,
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
      "seed": 275967255,
      "version": 1,
      "versionNonce": 739950505,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnm071043x",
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
        "elementId": "ndnm071010x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnm071022x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnm071043x",
      "type": "text",
      "x": 1410.75,
      "y": 311.25,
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
      "seed": 106166050,
      "version": 1,
      "versionNonce": 125507824,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "更新注册表",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnm071042x",
      "originalText": "更新注册表",
      "lineHeight": 1.25
    },
    {
      "id": "arnm071044x",
      "type": "arrow",
      "x": 1777.5,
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
      "seed": 505180350,
      "version": 1,
      "versionNonce": 574791129,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "atnm071045x",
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
        "elementId": "ndnm071012x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnm071024x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "atnm071045x",
      "type": "text",
      "x": 1733.4,
      "y": 311.25,
      "width": 88.2,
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
      "seed": 635291204,
      "version": 1,
      "versionNonce": 399587743,
      "isDeleted": false,
      "boundElements": null,
      "updated": 1732300000000,
      "link": null,
      "locked": false,
      "text": "失效租户缓存",
      "fontSize": 14,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnm071044x",
      "originalText": "失效租户缓存",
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
