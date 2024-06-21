"""Lazily import python functions, classes and model instances."""

import importlib


class LazyImport:
    """Lazily import Python functions, classes, and variable instances.

    This utility class is used to defer importation until the object is actually needed,
    which can be helpful for dynamically importing any object instance, provided the correct
    path is given.

    It adds a little complexity to the code, so it needs to be used judiciously.

    Example Usage:
        >>> lazy_import = LazyImport("path.to.Car")
        >>> car_class = lazy_import.get()
        >>> instance = car_class()  # If Car is a class
    """

    def __init__(self, path):
        """Initialise the class with the object's full path."""
        self.path = path
        self._object = None

    def get(self):
        """Import the object if not already imported."""
        if self._object is None:
            self._object = self._perform_import()
        return self._object

    def _perform_import(self):
        """Perform the actual importation of the object."""
        module_path, object_name = self.path.rsplit(".", 1)

        try:
            module = importlib.import_module(module_path)
            return getattr(module, object_name)
        except (ImportError, AttributeError) as e:
            msg = f"Cannot import '{object_name}' from '{module_path}'. Original error: {e}"
            raise ImportError(msg) from e
