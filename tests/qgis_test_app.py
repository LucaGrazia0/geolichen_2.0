"""Shut down a test-owned QGIS application before interpreter teardown."""

import gc

from qgis.PyQt.QtCore import QCoreApplication, QEvent
from qgis.core import QgsProject


def shutdown_qgis(app):
    app.closeAllWindows()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    QgsProject.instance().clear()
    # Release cyclic Python fixtures while the QGIS providers are still alive.
    gc.collect()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.exitQgis()
