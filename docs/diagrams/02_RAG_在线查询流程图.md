---

excalidraw-plugin: parsed
tags: [excalidraw]

---
==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠==


# Excalidraw Data

## Text Elements
企业级 RAG 在线查询流程图（横向） ^tt02001x

用户提问
(租户/角色) ^tx02003x

多轮指代消解
商品实体确认 ^tx02005x

意图路由 +
语义缓存 ^tx02007x

短路直接输出
(反问/缓存直出) ^tx02009x

本地混合检索
Dense+Sparse+ACL ^tx02011x

HyDE 假设检索
(fast跳过) ^tx02013x

百炼 MCP 联网
(fast跳过) ^tx02015x

轻量图谱检索
(深度图谱模式) ^tx02017x

RRF 融合
(向量+HyDE) ^tx02019x

8K Reranker
截断+父块回捞 ^tx02021x

Agentic 反思
低分扩展重检 ^tx02023x

MongoDB 父块库
(Small-to-Big) ^tx02025x

角标溯源生成
写回缓存+观测 ^tx02027x

Redis 语义缓存
(按租户隔离) ^tx02029x

SSE 流式答案
+ 引用图片 ^tx02031x

低分反问/拒答 ^tx02035x

缓存直出 ^tx02037x

fast/std/deep ^tx02040x

低分(<0.40) ^tx02049x

重检四路(≤1次) ^tx02051x

父块回捞 ^tx02053x

写回缓存 ^tx02057x

%%
## Drawing
```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "https://github.com/zsviczian/obsidian-excalidraw-plugin/releases/tag/2.0.0",
  "elements": [
    {
      "id": "tt02001x",
      "type": "text",
      "x": 75,
      "y": 35,
      "width": 444.6,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "企业级 RAG 在线查询流程图（横向）",
      "fontSize": 26,
      "fontFamily": 1,
      "textAlign": "left",
      "verticalAlign": "top",
      "containerId": null,
      "originalText": "企业级 RAG 在线查询流程图（横向）",
      "lineHeight": 1.25
    },
    {
      "id": "nd02002x",
      "type": "rectangle",
      "x": 72.5,
      "y": 471.0,
      "width": 215,
      "height": 88,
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
      "seed": 422,
      "version": 1,
      "versionNonce": 760,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx02003x",
          "type": "text"
        },
        {
          "id": "ar02032x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false
    },
    {
      "id": "tx02003x",
      "type": "text",
      "x": 82.5,
      "y": 492.5,
      "width": 195,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "用户提问\n(租户/角色)",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd02002x",
      "originalText": "用户提问\n(租户/角色)",
      "lineHeight": 1.25
    },
    {
      "id": "nd02004x",
      "type": "ellipse",
      "x": 386.0,
      "y": 466.0,
      "width": 228,
      "height": 98,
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
          "id": "tx02005x",
          "type": "text"
        },
        {
          "id": "ar02032x",
          "type": "arrow"
        },
        {
          "id": "ar02033x",
          "type": "arrow"
        },
        {
          "id": "ar02034x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": "[[查询/01_实体确认与问题改写.md]]",
      "locked": false
    },
    {
      "id": "tx02005x",
      "type": "text",
      "x": 396.0,
      "y": 492.5,
      "width": 208,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "多轮指代消解\n商品实体确认",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd02004x",
      "originalText": "多轮指代消解\n商品实体确认",
      "lineHeight": 1.25
    },
    {
      "id": "nd02006x",
      "type": "ellipse",
      "x": 706.0,
      "y": 466.0,
      "width": 228,
      "height": 98,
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
          "id": "tx02007x",
          "type": "text"
        },
        {
          "id": "ar02033x",
          "type": "arrow"
        },
        {
          "id": "ar02036x",
          "type": "arrow"
        },
        {
          "id": "ar02038x",
          "type": "arrow"
        },
        {
          "id": "ar02039x",
          "type": "arrow"
        },
        {
          "id": "ar02041x",
          "type": "arrow"
        },
        {
          "id": "ar02042x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": "[[查询/02_意图路由与语义缓存.md]]",
      "locked": false
    },
    {
      "id": "tx02007x",
      "type": "text",
      "x": 716.0,
      "y": 492.5,
      "width": 208,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "意图路由 +\n语义缓存",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd02006x",
      "originalText": "意图路由 +\n语义缓存",
      "lineHeight": 1.25
    },
    {
      "id": "nd02008x",
      "type": "rectangle",
      "x": 552.5,
      "y": 156.0,
      "width": 215,
      "height": 88,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#ffc9c9",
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
      "seed": 1244,
      "version": 1,
      "versionNonce": 2266,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx02009x",
          "type": "text"
        },
        {
          "id": "ar02034x",
          "type": "arrow"
        },
        {
          "id": "ar02036x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false
    },
    {
      "id": "tx02009x",
      "type": "text",
      "x": 562.5,
      "y": 177.5,
      "width": 195,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "短路直接输出\n(反问/缓存直出)",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd02008x",
      "originalText": "短路直接输出\n(反问/缓存直出)",
      "lineHeight": 1.25
    },
    {
      "id": "nd02010x",
      "type": "ellipse",
      "x": 1046.0,
      "y": 151.0,
      "width": 228,
      "height": 98,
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
          "id": "tx02011x",
          "type": "text"
        },
        {
          "id": "ar02038x",
          "type": "arrow"
        },
        {
          "id": "ar02043x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": "[[查询/03_本地向量混合检索.md]]",
      "locked": false
    },
    {
      "id": "tx02011x",
      "type": "text",
      "x": 1056.0,
      "y": 177.5,
      "width": 208,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "本地混合检索\nDense+Sparse+ACL",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd02010x",
      "originalText": "本地混合检索\nDense+Sparse+ACL",
      "lineHeight": 1.25
    },
    {
      "id": "nd02012x",
      "type": "ellipse",
      "x": 1046.0,
      "y": 361.0,
      "width": 228,
      "height": 98,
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
          "id": "tx02013x",
          "type": "text"
        },
        {
          "id": "ar02039x",
          "type": "arrow"
        },
        {
          "id": "ar02044x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": "[[查询/04_HyDE假设检索.md]]",
      "locked": false
    },
    {
      "id": "tx02013x",
      "type": "text",
      "x": 1056.0,
      "y": 387.5,
      "width": 208,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "HyDE 假设检索\n(fast跳过)",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd02012x",
      "originalText": "HyDE 假设检索\n(fast跳过)",
      "lineHeight": 1.25
    },
    {
      "id": "nd02014x",
      "type": "ellipse",
      "x": 1046.0,
      "y": 571.0,
      "width": 228,
      "height": 98,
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
          "id": "tx02015x",
          "type": "text"
        },
        {
          "id": "ar02041x",
          "type": "arrow"
        },
        {
          "id": "ar02046x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": "[[查询/05_百炼MCP联网搜索.md]]",
      "locked": false
    },
    {
      "id": "tx02015x",
      "type": "text",
      "x": 1056.0,
      "y": 597.5,
      "width": 208,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "百炼 MCP 联网\n(fast跳过)",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd02014x",
      "originalText": "百炼 MCP 联网\n(fast跳过)",
      "lineHeight": 1.25
    },
    {
      "id": "nd02016x",
      "type": "ellipse",
      "x": 1046.0,
      "y": 781.0,
      "width": 228,
      "height": 98,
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
      "seed": 2340,
      "version": 1,
      "versionNonce": 4274,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx02017x",
          "type": "text"
        },
        {
          "id": "ar02042x",
          "type": "arrow"
        },
        {
          "id": "ar02047x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": "[[查询/06_知识图谱混合检索.md]]",
      "locked": false
    },
    {
      "id": "tx02017x",
      "type": "text",
      "x": 1056.0,
      "y": 807.5,
      "width": 208,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "轻量图谱检索\n(深度图谱模式)",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd02016x",
      "originalText": "轻量图谱检索\n(深度图谱模式)",
      "lineHeight": 1.25
    },
    {
      "id": "nd02018x",
      "type": "ellipse",
      "x": 1386.0,
      "y": 256.0,
      "width": 228,
      "height": 98,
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
      "seed": 2614,
      "version": 1,
      "versionNonce": 4776,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx02019x",
          "type": "text"
        },
        {
          "id": "ar02043x",
          "type": "arrow"
        },
        {
          "id": "ar02044x",
          "type": "arrow"
        },
        {
          "id": "ar02045x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": "[[查询/07_RRF倒数排名融合.md]]",
      "locked": false
    },
    {
      "id": "tx02019x",
      "type": "text",
      "x": 1396.0,
      "y": 282.5,
      "width": 208,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "RRF 融合\n(向量+HyDE)",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd02018x",
      "originalText": "RRF 融合\n(向量+HyDE)",
      "lineHeight": 1.25
    },
    {
      "id": "nd02020x",
      "type": "ellipse",
      "x": 1716.0,
      "y": 466.0,
      "width": 228,
      "height": 98,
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
        "type": 2
      },
      "seed": 2888,
      "version": 1,
      "versionNonce": 5278,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx02021x",
          "type": "text"
        },
        {
          "id": "ar02045x",
          "type": "arrow"
        },
        {
          "id": "ar02046x",
          "type": "arrow"
        },
        {
          "id": "ar02047x",
          "type": "arrow"
        },
        {
          "id": "ar02048x",
          "type": "arrow"
        },
        {
          "id": "ar02050x",
          "type": "arrow"
        },
        {
          "id": "ar02052x",
          "type": "arrow"
        },
        {
          "id": "ar02054x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": "[[查询/08_跨编码器精排与父块回捞.md]]",
      "locked": false
    },
    {
      "id": "tx02021x",
      "type": "text",
      "x": 1726.0,
      "y": 492.5,
      "width": 208,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "8K Reranker\n截断+父块回捞",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd02020x",
      "originalText": "8K Reranker\n截断+父块回捞",
      "lineHeight": 1.25
    },
    {
      "id": "nd02022x",
      "type": "ellipse",
      "x": 1716.0,
      "y": 221.0,
      "width": 228,
      "height": 98,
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
      "seed": 3162,
      "version": 1,
      "versionNonce": 5780,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx02023x",
          "type": "text"
        },
        {
          "id": "ar02048x",
          "type": "arrow"
        },
        {
          "id": "ar02050x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": "[[查询/09_反思重检与查询扩展.md]]",
      "locked": false
    },
    {
      "id": "tx02023x",
      "type": "text",
      "x": 1726.0,
      "y": 247.5,
      "width": 208,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "Agentic 反思\n低分扩展重检",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd02022x",
      "originalText": "Agentic 反思\n低分扩展重检",
      "lineHeight": 1.25
    },
    {
      "id": "nd02024x",
      "type": "rectangle",
      "x": 1722.5,
      "y": 716.0,
      "width": 215,
      "height": 88,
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
          "id": "tx02025x",
          "type": "text"
        },
        {
          "id": "ar02052x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false
    },
    {
      "id": "tx02025x",
      "type": "text",
      "x": 1732.5,
      "y": 737.5,
      "width": 195,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "MongoDB 父块库\n(Small-to-Big)",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd02024x",
      "originalText": "MongoDB 父块库\n(Small-to-Big)",
      "lineHeight": 1.25
    },
    {
      "id": "nd02026x",
      "type": "ellipse",
      "x": 2046.0,
      "y": 466.0,
      "width": 228,
      "height": 98,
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
      "seed": 3710,
      "version": 1,
      "versionNonce": 6784,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx02027x",
          "type": "text"
        },
        {
          "id": "ar02054x",
          "type": "arrow"
        },
        {
          "id": "ar02055x",
          "type": "arrow"
        },
        {
          "id": "ar02056x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": "[[查询/10_答案生成与角标溯源.md]]",
      "locked": false
    },
    {
      "id": "tx02027x",
      "type": "text",
      "x": 2056.0,
      "y": 492.5,
      "width": 208,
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
      "seed": 3847,
      "version": 1,
      "versionNonce": 7035,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "角标溯源生成\n写回缓存+观测",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd02026x",
      "originalText": "角标溯源生成\n写回缓存+观测",
      "lineHeight": 1.25
    },
    {
      "id": "nd02028x",
      "type": "rectangle",
      "x": 2052.5,
      "y": 716.0,
      "width": 215,
      "height": 88,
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
      "seed": 3984,
      "version": 1,
      "versionNonce": 7286,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx02029x",
          "type": "text"
        },
        {
          "id": "ar02056x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false
    },
    {
      "id": "tx02029x",
      "type": "text",
      "x": 2062.5,
      "y": 737.5,
      "width": 195,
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
      "seed": 4121,
      "version": 1,
      "versionNonce": 7537,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "Redis 语义缓存\n(按租户隔离)",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd02028x",
      "originalText": "Redis 语义缓存\n(按租户隔离)",
      "lineHeight": 1.25
    },
    {
      "id": "nd02030x",
      "type": "rectangle",
      "x": 2382.5,
      "y": 471.0,
      "width": 215,
      "height": 88,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#ffc9c9",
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
      "seed": 4258,
      "version": 1,
      "versionNonce": 7788,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx02031x",
          "type": "text"
        },
        {
          "id": "ar02055x",
          "type": "arrow"
        }
      ],
      "updated": 1700000000000,
      "link": null,
      "locked": false
    },
    {
      "id": "tx02031x",
      "type": "text",
      "x": 2392.5,
      "y": 492.5,
      "width": 195,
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
      "seed": 4395,
      "version": 1,
      "versionNonce": 8039,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "SSE 流式答案\n+ 引用图片",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "nd02030x",
      "originalText": "SSE 流式答案\n+ 引用图片",
      "lineHeight": 1.25
    },
    {
      "id": "ar02032x",
      "type": "arrow",
      "x": 291.5,
      "y": 515,
      "width": 90.5,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          90.5,
          0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02002x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02004x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "ar02033x",
      "type": "arrow",
      "x": 618.0,
      "y": 515,
      "width": 84.0,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          84.0,
          0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02006x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "ar02034x",
      "type": "arrow",
      "x": 536,
      "y": 464.0,
      "width": 82.0,
      "height": 216.0,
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
          "id": "tx02035x",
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
          82.0,
          -216.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02008x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "tx02035x",
      "type": "text",
      "x": 519.65,
      "y": 357.43,
      "width": 106.5,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "低分反问/拒答",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ar02034x",
      "originalText": "低分反问/拒答",
      "lineHeight": 1.25
    },
    {
      "id": "ar02036x",
      "type": "arrow",
      "x": 784,
      "y": 464.0,
      "width": 82.0,
      "height": 216.0,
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
          "id": "tx02037x",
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
          -82.0,
          -216.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02008x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "tx02037x",
      "type": "text",
      "x": 714.1,
      "y": 357.43,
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
      "seed": 5217,
      "version": 1,
      "versionNonce": 9545,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "缓存直出",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ar02036x",
      "originalText": "缓存直出",
      "lineHeight": 1.25
    },
    {
      "id": "ar02038x",
      "type": "arrow",
      "x": 892,
      "y": 477,
      "width": 150.0,
      "height": 259.0,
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
      "seed": 5354,
      "version": 1,
      "versionNonce": 9796,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          150.0,
          -259
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02010x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "ar02039x",
      "type": "arrow",
      "x": 936.0,
      "y": 501,
      "width": 106.0,
      "height": 83.0,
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
      "seed": 5491,
      "version": 1,
      "versionNonce": 10047,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx02040x",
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
          106.0,
          -83
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02012x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "tx02040x",
      "type": "text",
      "x": 895.25,
      "y": 450.12,
      "width": 187.5,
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
      "seed": 5628,
      "version": 1,
      "versionNonce": 10298,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "fast/std/deep",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ar02039x",
      "originalText": "fast/std/deep",
      "lineHeight": 1.25
    },
    {
      "id": "ar02041x",
      "type": "arrow",
      "x": 936.0,
      "y": 529,
      "width": 106.0,
      "height": 83.0,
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
      "seed": 5765,
      "version": 1,
      "versionNonce": 10549,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          106.0,
          83
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02014x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "ar02042x",
      "type": "arrow",
      "x": 892,
      "y": 553,
      "width": 150.0,
      "height": 259.0,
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
      "seed": 5902,
      "version": 1,
      "versionNonce": 10800,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          150.0,
          259
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02016x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "ar02043x",
      "type": "arrow",
      "x": 1278.0,
      "y": 214,
      "width": 104.0,
      "height": 77.0,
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
      "seed": 6039,
      "version": 1,
      "versionNonce": 11051,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          104.0,
          77
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02010x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02018x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "ar02044x",
      "type": "arrow",
      "x": 1278.0,
      "y": 396,
      "width": 104.0,
      "height": 77.0,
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
      "seed": 6176,
      "version": 1,
      "versionNonce": 11302,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          104.0,
          -77
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02012x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02018x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "ar02045x",
      "type": "arrow",
      "x": 1618.0,
      "y": 323,
      "width": 134.0,
      "height": 156.0,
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
      "seed": 6313,
      "version": 1,
      "versionNonce": 11553,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          134.0,
          156
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02018x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02020x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "ar02046x",
      "type": "arrow",
      "x": 1278.0,
      "y": 608,
      "width": 434.0,
      "height": 79.0,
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
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          434.0,
          -79
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02014x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02020x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "ar02047x",
      "type": "arrow",
      "x": 1278.0,
      "y": 810,
      "width": 474.0,
      "height": 259.0,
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
      "seed": 6587,
      "version": 1,
      "versionNonce": 12055,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          474.0,
          -259
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02016x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02020x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "ar02048x",
      "type": "arrow",
      "x": 1875,
      "y": 466.0,
      "width": 0,
      "height": 147.0,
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
      "seed": 6724,
      "version": 1,
      "versionNonce": 12306,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx02049x",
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
          0,
          -147.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02020x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02022x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "tx02049x",
      "type": "text",
      "x": 1808.25,
      "y": 383.12,
      "width": 133.5,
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
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "低分(<0.40)",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ar02048x",
      "originalText": "低分(<0.40)",
      "lineHeight": 1.25
    },
    {
      "id": "ar02050x",
      "type": "arrow",
      "x": 1785,
      "y": 319.0,
      "width": 0,
      "height": 147.0,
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
      "seed": 6998,
      "version": 1,
      "versionNonce": 12808,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx02051x",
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
          0,
          147.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02022x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02020x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "tx02051x",
      "type": "text",
      "x": 1718.25,
      "y": 383.12,
      "width": 133.5,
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
      "seed": 7135,
      "version": 1,
      "versionNonce": 13059,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "重检四路(≤1次)",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ar02050x",
      "originalText": "重检四路(≤1次)",
      "lineHeight": 1.25
    },
    {
      "id": "ar02052x",
      "type": "arrow",
      "x": 1830,
      "y": 712.0,
      "width": 0,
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
      "seed": 7272,
      "version": 1,
      "versionNonce": 13310,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx02053x",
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
          0,
          -144.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02024x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02020x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "tx02053x",
      "type": "text",
      "x": 1797.0,
      "y": 630.62,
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
      "seed": 7409,
      "version": 1,
      "versionNonce": 13561,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "父块回捞",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ar02052x",
      "originalText": "父块回捞",
      "lineHeight": 1.25
    },
    {
      "id": "ar02054x",
      "type": "arrow",
      "x": 1948.0,
      "y": 515,
      "width": 94.0,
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
      "seed": 7546,
      "version": 1,
      "versionNonce": 13812,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          94.0,
          0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02020x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02026x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "ar02055x",
      "type": "arrow",
      "x": 2278.0,
      "y": 515,
      "width": 100.5,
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
      "seed": 7683,
      "version": 1,
      "versionNonce": 14063,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          100.5,
          0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02026x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02030x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "ar02056x",
      "type": "arrow",
      "x": 2160,
      "y": 568.0,
      "width": 0,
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
      "seed": 7820,
      "version": 1,
      "versionNonce": 14314,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "tx02057x",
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
          0,
          144.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "nd02026x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "nd02028x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "tx02057x",
      "type": "text",
      "x": 2127.0,
      "y": 630.62,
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
      "seed": 7957,
      "version": 1,
      "versionNonce": 14565,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1700000000000,
      "link": null,
      "locked": false,
      "text": "写回缓存",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ar02056x",
      "originalText": "写回缓存",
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
