# 导入核心依赖：数据类、环境变量读取、路径处理
from dataclasses import dataclass
import os
from dotenv import load_dotenv

# 提前加载.env配置文件（保持和原代码一致，只需执行一次）
load_dotenv()

# 定义Embedding配置（适配BGE-M3的所有配置，类名embedding_config）
@dataclass
class EmbeddingConfig:
    bge_m3_path: str  # 本地模型路径
    bge_m3: str       # 模型仓库标识
    bge_device: str   # 运行设备(cuda:0/cpu)
    bge_fp16: bool    # 是否开启半精度（1=True/0=False）
    mode: str         # 推理模式：local=本地加载模型 / remote=独立HTTP推理服务(TEI/Xinference)
    remote_url: str   # 独立推理服务地址（mode=remote 时生效）
    remote_api_key: str  # 独立推理服务鉴权Key（可空）


def _resolve_mode() -> str:
    """解析并校验 EMBEDDING_MODE，非法值安全回落到 local，避免启动期异常"""
    mode = (os.getenv("EMBEDDING_MODE") or "local").strip().lower()
    return mode if mode in ("local", "remote") else "local"


# 实例化配置对象，和原代码lm_config风格保持一致
embedding_config = EmbeddingConfig(
    bge_m3_path=os.getenv("BGE_M3_PATH"),
    bge_m3=os.getenv("BGE_M3"),
    bge_device=os.getenv("BGE_DEVICE"),
    # 特殊处理：将.env中的1/0转为布尔值，兼容常见的数字/字符串格式
    bge_fp16=os.getenv("BGE_FP16") in ("1", "True", "true", 1),
    # 独立推理配置：默认走本地，配置后可切换至 TEI/Xinference 等远程服务
    mode=_resolve_mode(),
    remote_url=os.getenv("EMBEDDING_REMOTE_URL") or "",
    remote_api_key=os.getenv("EMBEDDING_REMOTE_API_KEY") or ""
)