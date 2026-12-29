# PyInstaller hook override for this project's local ``humanize.py`` module.
#
# The PyInstaller contrib hook for PyPI's ``humanize`` package calls
# copy_metadata('humanize'), which fails because this project ships its own
# lightweight ``humanize.py`` helper module and the PyPI package is not
# installed. Nothing extra needs to be bundled for the local module, so this
# hook intentionally does nothing (an --additional-hooks-dir hook overrides the
# contrib hook of the same name).
