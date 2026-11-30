---

excalidraw-plugin: parsed
tags: [excalidraw]

---
==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠==


# Excalidraw Data

## Text Elements
切片入库与无空窗热切换流程 ^ttnm071001x

刷盘失败保护
跳过删旧防检索空窗 ^txnm071003x

输入状态
向量切片与治理字段 ^txnm071005x

1. 校验与表核验
角色截断16/建双索引 ^txnm071007x

2. 热切(1/4) 插新
写入激活切片并刷盘 ^txnm071009x

3. 热切(2/4) 删旧
删旧向量与旧父块 ^txnm071011x

4. 热切(3/4) 改版
更新文档版本注册表 ^txnm071013x

5. 热切(4/4) 清缓
无条件清租户缓存 ^txnm071015x

输出状态
入库版本与完成状态 ^txnm071017x

Schema 校验拦截
不兼容时抛错提示 ^txnm071019x

Milvus 切片集合
HNSW + 稀疏双索引 ^txnm071021x

MongoDB 文档库
父块清理与版本表 ^txnm071023x

语义缓存底座
按租户失效防脏读 ^txnm071025x

add_running ^txnm071027x

flush=True ^txnm071030x

flush=False ^txnm071035x

仍执行清缓存 ^txnm071037x

不兼容 ^txnm071039x

insert+flush ^txnm071041x

删旧向量 ^txnm071043x

删旧父块 ^txnm071045x

更新注册表 ^txnm071047x

失效租户缓存 ^txnm071049x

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
      "width": 304.2,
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
      "updated": 1796020242456,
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
      "type": "ellipse",
      "x": 1162.5,
      "y": 105.0,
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
      "seed": 422,
      "version": 1,
      "versionNonce": 760,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071003x",
          "type": "text"
        },
        {
          "id": "arnm071034x",
          "type": "arrow"
        },
        {
          "id": "arnm071036x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071003x",
      "type": "text",
      "x": 1172.5,
      "y": 132.5,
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
      "seed": 559,
      "version": 1,
      "versionNonce": 1011,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "刷盘失败保护\n跳过删旧防检索空窗",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071002x",
      "originalText": "刷盘失败保护\n跳过删旧防检索空窗",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071004x",
      "type": "rectangle",
      "x": 40.0,
      "y": 340.0,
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
      "seed": 696,
      "version": 1,
      "versionNonce": 1262,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071005x",
          "type": "text"
        },
        {
          "id": "arnm071026x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071005x",
      "type": "text",
      "x": 50.0,
      "y": 362.5,
      "width": 180,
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
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "输入状态\n向量切片与治理字段",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071004x",
      "originalText": "输入状态\n向量切片与治理字段",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071006x",
      "type": "ellipse",
      "x": 335.0,
      "y": 335.0,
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
      "seed": 970,
      "version": 1,
      "versionNonce": 1764,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071007x",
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
          "id": "arnm071038x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071007x",
      "type": "text",
      "x": 345.0,
      "y": 362.5,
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
      "seed": 1107,
      "version": 1,
      "versionNonce": 2015,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "1. 校验与表核验\n角色截断16/建双索引",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071006x",
      "originalText": "1. 校验与表核验\n角色截断16/建双索引",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071008x",
      "type": "ellipse",
      "x": 665.0,
      "y": 335.0,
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
      "seed": 1244,
      "version": 1,
      "versionNonce": 2266,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071009x",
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
          "id": "arnm071034x",
          "type": "arrow"
        },
        {
          "id": "arnm071040x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071009x",
      "type": "text",
      "x": 675.0,
      "y": 362.5,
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
      "seed": 1381,
      "version": 1,
      "versionNonce": 2517,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "2. 热切(1/4) 插新\n写入激活切片并刷盘",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071008x",
      "originalText": "2. 热切(1/4) 插新\n写入激活切片并刷盘",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071010x",
      "type": "ellipse",
      "x": 1000.0,
      "y": 335.0,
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
      "seed": 1518,
      "version": 1,
      "versionNonce": 2768,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071011x",
          "type": "text"
        },
        {
          "id": "arnm071029x",
          "type": "arrow"
        },
        {
          "id": "arnm071031x",
          "type": "arrow"
        },
        {
          "id": "arnm071042x",
          "type": "arrow"
        },
        {
          "id": "arnm071044x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071011x",
      "type": "text",
      "x": 1010.0,
      "y": 362.5,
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
      "seed": 1655,
      "version": 1,
      "versionNonce": 3019,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "3. 热切(2/4) 删旧\n删旧向量与旧父块",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071010x",
      "originalText": "3. 热切(2/4) 删旧\n删旧向量与旧父块",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071012x",
      "type": "ellipse",
      "x": 1330.0,
      "y": 335.0,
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
      "seed": 1792,
      "version": 1,
      "versionNonce": 3270,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071013x",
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
          "id": "arnm071046x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071013x",
      "type": "text",
      "x": 1340.0,
      "y": 362.5,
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
      "seed": 1929,
      "version": 1,
      "versionNonce": 3521,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "4. 热切(3/4) 改版\n更新文档版本注册表",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071012x",
      "originalText": "4. 热切(3/4) 改版\n更新文档版本注册表",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071014x",
      "type": "ellipse",
      "x": 1660.0,
      "y": 335.0,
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
      "seed": 2066,
      "version": 1,
      "versionNonce": 3772,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071015x",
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
          "id": "arnm071036x",
          "type": "arrow"
        },
        {
          "id": "arnm071048x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071015x",
      "type": "text",
      "x": 1670.0,
      "y": 362.5,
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
      "seed": 2203,
      "version": 1,
      "versionNonce": 4023,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "5. 热切(4/4) 清缓\n无条件清租户缓存",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071014x",
      "originalText": "5. 热切(4/4) 清缓\n无条件清租户缓存",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071016x",
      "type": "rectangle",
      "x": 1990.0,
      "y": 340.0,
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
      "seed": 2340,
      "version": 1,
      "versionNonce": 4274,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071017x",
          "type": "text"
        },
        {
          "id": "arnm071033x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071017x",
      "type": "text",
      "x": 2000.0,
      "y": 362.5,
      "width": 180,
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
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "输出状态\n入库版本与完成状态",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071016x",
      "originalText": "输出状态\n入库版本与完成状态",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071018x",
      "type": "ellipse",
      "x": 335.0,
      "y": 565.0,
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
      "seed": 2614,
      "version": 1,
      "versionNonce": 4776,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071019x",
          "type": "text"
        },
        {
          "id": "arnm071038x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071019x",
      "type": "text",
      "x": 345.0,
      "y": 592.5,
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
      "seed": 2751,
      "version": 1,
      "versionNonce": 5027,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "Schema 校验拦截\n不兼容时抛错提示",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071018x",
      "originalText": "Schema 校验拦截\n不兼容时抛错提示",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071020x",
      "type": "rectangle",
      "x": 665.0,
      "y": 570.0,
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
      "seed": 2888,
      "version": 1,
      "versionNonce": 5278,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071021x",
          "type": "text"
        },
        {
          "id": "arnm071040x",
          "type": "arrow"
        },
        {
          "id": "arnm071042x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071021x",
      "type": "text",
      "x": 675.0,
      "y": 592.5,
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
      "seed": 3025,
      "version": 1,
      "versionNonce": 5529,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "Milvus 切片集合\nHNSW + 稀疏双索引",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndnm071020x",
      "originalText": "Milvus 切片集合\nHNSW + 稀疏双索引",
      "lineHeight": 1.25
    },
    {
      "id": "ndnm071022x",
      "type": "rectangle",
      "x": 1330.0,
      "y": 570.0,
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
      "seed": 3162,
      "version": 1,
      "versionNonce": 5780,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071023x",
          "type": "text"
        },
        {
          "id": "arnm071044x",
          "type": "arrow"
        },
        {
          "id": "arnm071046x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071023x",
      "type": "text",
      "x": 1340.0,
      "y": 592.5,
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
      "seed": 3299,
      "version": 1,
      "versionNonce": 6031,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "MongoDB 文档库\n父块清理与版本表",
      "fontSize": 18,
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
      "x": 1660.0,
      "y": 570.0,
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
      "seed": 3436,
      "version": 1,
      "versionNonce": 6282,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071025x",
          "type": "text"
        },
        {
          "id": "arnm071048x",
          "type": "arrow"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false
    },
    {
      "id": "txnm071025x",
      "type": "text",
      "x": 1670.0,
      "y": 592.5,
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
      "seed": 3573,
      "version": 1,
      "versionNonce": 6533,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "语义缓存底座\n按租户失效防脏读",
      "fontSize": 18,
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
      "y": 385.0,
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
      "seed": 3710,
      "version": 1,
      "versionNonce": 6784,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071027x",
          "type": "text"
        }
      ],
      "updated": 1796020242456,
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
      "id": "txnm071027x",
      "type": "text",
      "x": 207.25,
      "y": 375.62,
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
      "seed": 3847,
      "version": 1,
      "versionNonce": 7035,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "add_running",
      "fontSize": 15,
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
      "y": 385.0,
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
      "seed": 3984,
      "version": 1,
      "versionNonce": 7286,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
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
      "id": "arnm071029x",
      "type": "arrow",
      "x": 909.0,
      "y": 385.0,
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
      "seed": 4121,
      "version": 1,
      "versionNonce": 7537,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071030x",
          "type": "text"
        }
      ],
      "updated": 1796020242456,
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
      "id": "txnm071030x",
      "type": "text",
      "x": 879.0,
      "y": 375.62,
      "width": 147.0,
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
      "seed": 4258,
      "version": 1,
      "versionNonce": 7788,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "flush=True",
      "fontSize": 15,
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
      "y": 385.0,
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
      "seed": 4395,
      "version": 1,
      "versionNonce": 8039,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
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
      "id": "arnm071032x",
      "type": "arrow",
      "x": 1569.0,
      "y": 385.0,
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
      "seed": 4532,
      "version": 1,
      "versionNonce": 8290,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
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
      "id": "arnm071033x",
      "type": "arrow",
      "x": 1899.0,
      "y": 385.0,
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
      "seed": 4669,
      "version": 1,
      "versionNonce": 8541,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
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
        "elementId": "ndnm071014x",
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
      "id": "arnm071034x",
      "type": "arrow",
      "x": 868,
      "y": 344,
      "width": 317.0,
      "height": 159.0,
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
      "seed": 4806,
      "version": 1,
      "versionNonce": 8792,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071035x",
          "type": "text"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          317,
          -159
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnm071008x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndnm071002x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txnm071035x",
      "type": "text",
      "x": 946.25,
      "y": 255.12,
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
      "seed": 4943,
      "version": 1,
      "versionNonce": 9043,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "flush=False",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnm071034x",
      "originalText": "flush=False",
      "lineHeight": 1.25
    },
    {
      "id": "arnm071036x",
      "type": "arrow",
      "x": 1380,
      "y": 185,
      "width": 315.0,
      "height": 159.0,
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
      "seed": 5080,
      "version": 1,
      "versionNonce": 9294,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071037x",
          "type": "text"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          315,
          159
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnm071002x",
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
      "id": "txnm071037x",
      "type": "text",
      "x": 1491.0,
      "y": 255.12,
      "width": 93.0,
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
      "seed": 5217,
      "version": 1,
      "versionNonce": 9545,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "仍执行清缓存",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnm071036x",
      "originalText": "仍执行清缓存",
      "lineHeight": 1.25
    },
    {
      "id": "arnm071038x",
      "type": "arrow",
      "x": 452.5,
      "y": 439.0,
      "width": 0,
      "height": 122.0,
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
      "seed": 5354,
      "version": 1,
      "versionNonce": 9796,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071039x",
          "type": "text"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          0.0,
          122.0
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
      "id": "txnm071039x",
      "type": "text",
      "x": 426.25,
      "y": 490.62,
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
      "seed": 5491,
      "version": 1,
      "versionNonce": 10047,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "不兼容",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnm071038x",
      "originalText": "不兼容",
      "lineHeight": 1.25
    },
    {
      "id": "arnm071040x",
      "type": "arrow",
      "x": 785.0,
      "y": 439.0,
      "width": 0,
      "height": 127.0,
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
      "seed": 5628,
      "version": 1,
      "versionNonce": 10298,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071041x",
          "type": "text"
        }
      ],
      "updated": 1796020242456,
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
        "elementId": "ndnm071008x",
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
      "id": "txnm071041x",
      "type": "text",
      "x": 698.0,
      "y": 493.12,
      "width": 174.0,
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
      "seed": 5765,
      "version": 1,
      "versionNonce": 10549,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "insert+flush",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnm071040x",
      "originalText": "insert+flush",
      "lineHeight": 1.25
    },
    {
      "id": "arnm071042x",
      "type": "arrow",
      "x": 1035,
      "y": 424,
      "width": 167.0,
      "height": 144.0,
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
      "seed": 5902,
      "version": 1,
      "versionNonce": 10800,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071043x",
          "type": "text"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          -167,
          144
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndnm071010x",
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
      "id": "txnm071043x",
      "type": "text",
      "x": 918.5,
      "y": 486.62,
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
      "seed": 6039,
      "version": 1,
      "versionNonce": 11051,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "删旧向量",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnm071042x",
      "originalText": "删旧向量",
      "lineHeight": 1.25
    },
    {
      "id": "arnm071044x",
      "type": "arrow",
      "x": 1200,
      "y": 424,
      "width": 165.0,
      "height": 144.0,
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
      "seed": 6176,
      "version": 1,
      "versionNonce": 11302,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071045x",
          "type": "text"
        }
      ],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          165,
          144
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
      "id": "txnm071045x",
      "type": "text",
      "x": 1249.5,
      "y": 486.62,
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
      "seed": 6313,
      "version": 1,
      "versionNonce": 11553,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "删旧父块",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnm071044x",
      "originalText": "删旧父块",
      "lineHeight": 1.25
    },
    {
      "id": "arnm071046x",
      "type": "arrow",
      "x": 1447.5,
      "y": 439.0,
      "width": 0,
      "height": 127.0,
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
      "seed": 6450,
      "version": 1,
      "versionNonce": 11804,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071047x",
          "type": "text"
        }
      ],
      "updated": 1796020242456,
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
        "elementId": "ndnm071012x",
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
      "id": "txnm071047x",
      "type": "text",
      "x": 1407.75,
      "y": 493.12,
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
      "seed": 6587,
      "version": 1,
      "versionNonce": 12055,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "更新注册表",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnm071046x",
      "originalText": "更新注册表",
      "lineHeight": 1.25
    },
    {
      "id": "arnm071048x",
      "type": "arrow",
      "x": 1777.5,
      "y": 439.0,
      "width": 0,
      "height": 127.0,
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
      "seed": 6724,
      "version": 1,
      "versionNonce": 12306,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txnm071049x",
          "type": "text"
        }
      ],
      "updated": 1796020242456,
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
        "elementId": "ndnm071014x",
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
      "id": "txnm071049x",
      "type": "text",
      "x": 1731.0,
      "y": 493.12,
      "width": 93.0,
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
      "seed": 6861,
      "version": 1,
      "versionNonce": 12557,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1796020242456,
      "link": null,
      "locked": false,
      "text": "失效租户缓存",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arnm071048x",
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
