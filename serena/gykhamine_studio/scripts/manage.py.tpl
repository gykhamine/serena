#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def _autoreload_tolerant():
    """Nuitka ajoute puis retire des modules temporaires (ex. `nuitka_types_patch`) dans sys.modules pendant le
    chargement des .so ; le thread de rechargement de Django plantait alors en KeyError. On lit avec .get()."""
    import weakref
    from django.utils import autoreload as ar

    def iter_all_python_module_files():
        modules = tuple(m for m in map(sys.modules.get, sorted(sys.modules))
                        if m is not None and not isinstance(m, weakref.ProxyTypes))
        return ar.iter_modules_and_files(modules, frozenset(ar._error_files))

    ar.iter_all_python_module_files = iter_all_python_module_files


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'gyplatform.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    _autoreload_tolerant()
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
