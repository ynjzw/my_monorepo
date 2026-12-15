# tools.py
import json

# 1. Schema 定义
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "add_item",
            "description": "向数组末尾添加一个元素",
            "parameters": {
                "type": "object",
                "properties": {
                    "item": {"type": "string", "description": "要添加的元素"}
                },
                "required": ["item"]
            }
        }
    },
    # ... remove_item, list_items 同理
    {
        "type": "function",
        "function": {
            "name": "remove_item",
            "description": "从数组中移除一个元素",
            "parameters": {
                "type": "object",
                "properties": {
                    "item": {"type": "string", "description": "要移除的元素"}
                },
                "required": ["item"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_item",
            "description": "创建一个新元素",
            "parameters": {
                "type": "object",
                "properties": {
                    "item": {"type": "string", "description": "要创建的元素"}
                },
                "required": ["item"]
            }
        }
    },
]

# 2. 真实实现
def add_item(item: str, state: list) -> str:
    state.append(item)
    return f"已添加，当前数组：{state}"

# 3. 分发器
def dispatch(name: str, args: dict, state: list) -> str:
    if name == "add_item":
        return add_item(args["item"], state)
    # ... 其他分支
    return "未知操作"