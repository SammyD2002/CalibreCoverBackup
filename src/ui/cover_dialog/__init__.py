# Initialize toplevel module items
from .cover_model import BookCoverItemModel,CoverDataRole,BookCoverItem,CheckableBookCoverItem,CheckProxyModel,NoCheckProxyModel
from .cover_view import CoverListView
from .preview import PreviewWidget
from qt.core import (Qt,QDialog,QLabel,QDialogButtonBox,QVBoxLayout,QPersistentModelIndex,QModelIndex,QIdentityProxyModel)
from typing import override
'''
def destroyItem(item):
    if item.hasChildren():
        c = item.takeColumn(0)
        for ci in c:
            destroyItem(ci)
    item.clearData()    

def swapViewerModel(viewer,nmodel):
    model = viewer.model()
    smodel = viewer.selectionModel()
    viewer.setModel(nmodel)
    if model is None: return
    destroyItem(model.invisibleRootItem())
    model.clear()
    if smodel is not None: smodel.deleteLater()
    model.deleteLater()
'''
class CoverSelectDialogBase(QDialog):
    @property
    def proxy(self):
        return self.viewer.model()
    @property
    def model(self):
        if (pr := self.proxy) is not None: return pr.sourceModel()
    @property
    def selection(self):
        raise NotImplementedError()
    def revert(self):
        raise NotImplementedError()
    def __init__(self,book,parent=None,*,prompt=None):
        QDialog.__init__(self,parent)
        # Set layout
        self.setLayout(lay := QVBoxLayout())
        # Intialize prompt message
        lay.addWidget(self.__init_prompt__(prompt))
        # Initialize viewer and preview widget.
        lay.addWidget(self.__init_list__(),3)
        lay.addWidget(self.__init_preview__(),6)
        self.prepareCoverWidgets(book,self.viewer,self.preview)
        # Prepare the decision button box
        lay.addWidget(self.__init_decision__())
        self.decision.accepted.connect(self.accept)
        self.decision.rejected.connect(self.reject)

    def __init_prompt__(self,prompt):
        '''
        Creates prompt and returns widget.
        Can be overridden by subclass to add more widgets between prompt and preview.
        '''
        self.prompt = QLabel(self._default_prompt if prompt is None else prompt)
        return self.prompt
        
    def __init_list__(self):
        '''
        Creates list and returns it.
        Can be overridden by subclass to add more widgets between prompt and preview.
        '''
        self.viewer = CoverListView(self)
        return self.viewer

    def __init_preview__(self):
        '''
        Creates cover preview widget.
        '''
        self.preview = PreviewWidget(self)
        return self.preview

    def __init_decision__(self):
        '''
        Creates buttons used to accept/reject dialog.
        '''
        self.decision = QDialogButtonBox()
        self.decision.setStandardButtons(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        return self.decision

    def loadBookModel(self,book):
        #print(dir(book))
        #print(vars(book))
        model = BookCoverItemModel()
        #pm = db.cover(book.book_id,as_pixmap=True)
        pm = book.current_pixmap
        model.appendRow(base := self._item_cls(pm))
        if pm is None: print('LOADED COVER WAS None!')
        elif pm.isNull(): print('Pixmap is not valid!')
        #m.destroyed.connect(lambda: print(f"Model destruction for book {book} detected"))
        model.setHorizontalHeaderLabels(["Backup Filename"])
        for r in range(len(book.ext_paths)):
            base.setChild(r, self._item_cls(book.ext_paths[r]))
        self.book = book
        return base,model
    def prepareCoverWidgets(self,book,viewer,preview):
        omodel = viewer.model()
        if omodel is not None:
            omodel.clear()
            smodel = viewer.selectionModel()
            if smodel is not None: smodel.deleteLater()
            omodel.deleteLater()
        base,model = self.loadBookModel(book)
        pr = self._proxy_cls(viewer)
        pr.setSourceModel(model)
        viewer.setModel(pr)
        #print('Finished setModel()')
        viewer.setRootIndex(root := pr.mapFromSource(base.index()))
        #print('ROOT VALIDITY:',root.isValid())
        viewer.setCurrentIndex(top := pr.index(0,0,root))
        rsize, rc = BookCoverItemModel.loadCover(pr,viewer.rootIndex())
        #viewer.rootCoverChanged.emit(rsize, rc.pixmap(rsize))
        preview.updateCurrent(rsize,rc.pixmap(rsize))
        csize, cc = BookCoverItemModel.loadCover(pr, top)
        #viewer.coverChanged.emit(csize, cc.pixmap(csize))
        preview.updateBackup(csize,cc.pixmap(csize))
        viewer.resizeColumnToContents(1)
        viewer.coverChanged.connect(preview.updateBackup)

class CoverSelectDialog(CoverSelectDialogBase):
    _item_cls = BookCoverItem
    _proxy_cls = NoCheckProxyModel
    _default_prompt:str = 'Select cover image'
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.__selected = QPersistentModelIndex()
    @override
    def accept(self):
        pr = self.viewer.model()
        if pr is None: raise ValueError('Called accept without proxy set')
        if pr.sourceModel() is None: raise ValueError('Called accept with no source model set in proxy.')
        self.__selected = QPersistentModelIndex(pr.mapToSource(self.viewer.currentIndex()))
        super().accept()
    @CoverSelectDialogBase.selection.getter
    def selection(self):
        return [self.__selected.data(CoverDataRole.PathRole)] if self.__selected.isValid() else []
    @override
    def revert(self):
        self.viewer.setCurrentIndex(QModelIndex(self.__selected))
        
class MultiCoverSelectDialog(CoverSelectDialogBase):
    _item_cls = CheckableBookCoverItem
    _proxy_cls = CheckProxyModel
    _default_prompt:str = 'Select cover image(s)'
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.viewer.enableUserCheck()
    @CoverSelectDialogBase.selection.getter
    def selection(self):
        r = self.model.item(0)
        paths = []
        if r.hasChildren():
            #print(f'root has {r.rowCount()} Children')
            for ci in range(r.rowCount()):
                c = r.child(ci)
                if c is not None and Qt.CheckState(c.checkState()) == Qt.CheckState.Checked:
                    paths.append(c.cover_path)
        return paths
    @override
    def revert(self):
        self.viewer.model().revert()
