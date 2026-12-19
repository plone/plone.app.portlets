from Acquisition import aq_base
from plone.app.portlets.browser.adding import PortletAdding
from plone.app.portlets.portlets import classic
from plone.app.portlets.storage import PortletAssignmentMapping
from plone.app.portlets.tests.base import PortletsTestCase
from plone.portlets.interfaces import IPortletAssignmentMapping
from plone.portlets.interfaces import IPortletManager
from zope.component import getGlobalSiteManager
from zope.component import getMultiAdapter
from zope.component import getUtility
from zope.container.interfaces import INameChooser
from zope.interface import Interface
from zope.publisher.interfaces import NotFound
from zope.publisher.interfaces.browser import IBrowserPublisher
from zope.publisher.interfaces.browser import IDefaultBrowserLayer

import unittest


class TestNameChooser(PortletsTestCase):
    def testNameChooser(self):
        mapping = PortletAssignmentMapping()
        chooser = INameChooser(mapping)
        c = classic.Assignment()
        mapping[chooser.chooseName(None, c)] = c
        self.assertTrue(c.__name__)
        d = classic.Assignment()
        self.assertFalse(chooser.chooseName(None, d) == c.__name__)


class TestContextMapping(PortletsTestCase):
    def afterSetUp(self):
        self.manager = getUtility(IPortletManager, name="plone.leftcolumn")

    def testAdapting(self):
        mapping = getMultiAdapter(
            (self.folder, self.manager), IPortletAssignmentMapping
        )
        self.assertEqual(0, len(mapping))

    def testEquivalence(self):
        mapping = getMultiAdapter(
            (self.folder, self.manager), IPortletAssignmentMapping
        )
        c = classic.Assignment()
        mapping["foo"] = c

        mapping2 = getMultiAdapter(
            (self.folder, self.manager), IPortletAssignmentMapping
        )
        self.assertEqual(mapping2["foo"], c)


class TestTraverser(PortletsTestCase):
    def afterSetUp(self):
        self.mapping = PortletAssignmentMapping()
        c = classic.Assignment()
        self.mapping["foo"] = c
        self.traverser = getMultiAdapter(
            (self.mapping, self.folder.REQUEST), IBrowserPublisher
        )

    def testTraverseToName(self):
        obj = self.traverser.publishTraverse(self.folder.REQUEST, "foo")
        self.assertTrue(aq_base(obj) is aq_base(self.mapping["foo"]))
        self.assertTrue(obj.aq_parent is self.mapping)

    def testTraverseToView(self):
        view = self.traverser.publishTraverse(self.folder.REQUEST, "+")
        self.assertTrue(isinstance(view, PortletAdding))
        self.assertTrue(view.aq_parent is self.mapping)

    def testTraverseToViewWithoutAcquisition(self):
        # A view does not need to support acquisition, e.g. resolveuid.
        class PlainView:
            def __init__(self, context, request):
                self.context = context
                self.request = request

        sm = getGlobalSiteManager()
        required = (Interface, IDefaultBrowserLayer)
        sm.registerAdapter(PlainView, required, Interface, name="plain-view")
        self.addCleanup(
            sm.unregisterAdapter, PlainView, required, Interface, name="plain-view"
        )

        view = self.traverser.publishTraverse(self.folder.REQUEST, "plain-view")
        self.assertTrue(isinstance(view, PlainView))
        self.assertTrue(view.context is self.mapping)

    def testTraverseToNonExistent(self):
        self.assertRaises(
            NotFound, self.traverser.publishTraverse, self.folder.REQUEST, "bar"
        )


def test_suite():
    suite = unittest.TestSuite()
    suite.addTest(unittest.defaultTestLoader.loadTestsFromTestCase(TestContextMapping))
    suite.addTest(unittest.defaultTestLoader.loadTestsFromTestCase(TestTraverser))
    suite.addTest(unittest.defaultTestLoader.loadTestsFromTestCase(TestNameChooser))
    return suite
