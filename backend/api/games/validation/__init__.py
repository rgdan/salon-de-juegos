from .connect4 import ACTION_FIELDS as CONNECT4_ACTIONS, Connect4ConfigSerializer
from .memory import ACTION_FIELDS as MEMORY_ACTIONS, MemoryConfigSerializer

CONFIG_SERIALIZERS = {
    "memory": MemoryConfigSerializer,
    "connect4": Connect4ConfigSerializer,
}

ACTION_FIELDS = {**MEMORY_ACTIONS, **CONNECT4_ACTIONS}
