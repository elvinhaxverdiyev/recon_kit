"""Hypothesis yüklənə bilmirsə (məsələn, Windows Uygulama Denetimi
`_native` DLL-ni bloklayanda), ondan asılı testləri buraxır və
hypothesis pytest plugin-ini söndürür.
"""

from pathlib import Path

try:
    import hypothesis  # noqa: F401
except Exception:  # ImportError və ya DLL xətası
    _HYPOTHESIS_BROKEN = True
    _here = Path(__file__).parent
    collect_ignore = [
        path.name
        for path in _here.glob("test_*.py")
        if "hypothesis" in path.read_text(encoding="utf-8")
    ]
else:
    _HYPOTHESIS_BROKEN = False


def pytest_configure(config):
    if not _HYPOTHESIS_BROKEN:
        return

    manager = config.pluginmanager
    for name in ("hypothesispytest", "hypothesis"):
        plugin = manager.get_plugin(name)
        if plugin is not None:
            manager.unregister(plugin)