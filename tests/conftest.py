import sys
from unittest.mock import MagicMock

# Pre-populate sys.modules so that
# 'from ansible.module_utils.basic import AnsibleModule, env_fallback' succeeds
# without ansible being installed.
_basic_mock = MagicMock()
sys.modules.setdefault("ansible", MagicMock())
sys.modules.setdefault("ansible.module_utils", MagicMock())
sys.modules.setdefault("ansible.module_utils.basic", _basic_mock)
