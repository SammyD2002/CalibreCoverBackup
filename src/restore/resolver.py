from ..ui.cover_dialog import CoverSelectDialog
from ..base import RestoreStatus,Resolution
from ..base.prompt_handler import prompt_handler
from ..ui import AccentPushButton,AccentCustomPushButton,ActionButtonMixin
from . import RestoreResolution
from qt.core import (QButtonGroup,QCheckBox,QVBoxLayout,QPushButton,Qt,QPalette,QColor,QDialog)
from typing import override
class RestorePromptHandler(prompt_handler):
    @override
    def _startPrompt(self,book):
        return RestoreDialog(book,book.book_id != self.last_id,self.parent())
    @override
    def _finishPrompt(self,result,prompt):
        return prompt.make_resolution()
class RestoreButtonMixin(ActionButtonMixin):
    @override
    def make_resolution(self):
        return RestoreResolution(Resolution.Scope.All,self.group().id(self),book=self.parent().book.book_id) if (gl := self.gl_scope) is None else RestoreResolution(gl, self.group().id(self))

ActionButton = type('ActionButton',(RestoreButtonMixin,AccentPushButton),{})

class RestoreButton(RestoreButtonMixin,AccentCustomPushButton):
    def __init__(self,label:str,l2='Do this for all titles with multiple existing backups',parent=None):
        super().__init__(label,parent)
        self.__gl_check = QCheckBox(l2)
        self._add_body_widget(self.__gl_check) 
        #self.toggled.connect(self.print_colors)
        p = self.__gl_check.palette()
        p.setColor(QPalette.ColorGroup.Disabled,QPalette.ColorRole.WindowText,p.color(QPalette.ColorGroup.Disabled,QPalette.ColorRole.Text))
        self.__gl_check.setPalette(p)
        #self.toggled.connect(self.__gl_check.setEnabled)
        #self.__gl_check.setEnabled(False)
    '''
    def print_colors(self):
        print('COLOR GROUP:',self.__gl_check.palette().currentColorGroup().name)
        for g in QPalette.ColorGroup:
            s = g.name + ':'
            for r in [QPalette.ColorRole.Text,QPalette.ColorRole.ButtonText,QPalette.ColorRole.BrightText,QPalette.ColorRole.WindowText]:
                s += f' {r.name}:{self.__gl_check.palette().color(QPalette.ColorGroup(g),r).name(QColor.NameFormat.HexRgb)}'
            print(s)
        print('TEXT ROLE (D I A)',self.__gl_check.palette().color(QPalette.ColorGroup.Disabled,).name(QColor.NameFormat.HexRgb),\
            self.__gl_check.palette().color(QPalette.ColorGroup.Inactive,QPalette.ColorRole.Text).name(QColor.NameFormat.HexRgb),\
            self.__gl_check.palette().color(QPalette.ColorGroup.Active,QPalette.ColorRole.Text).name(QColor.NameFormat.HexRgb))
        print('BUTTONTEXT ROLE (D I A)',self.__gl_check.palette().color(QPalette.ColorGroup.Disabled,).name(QColor.NameFormat.HexRgb),\
            self.__gl_check.palette().color(QPalette.ColorGroup.Inactive,QPalette.ColorRole.ButtonText).name(QColor.NameFormat.HexRgb),\
            self.__gl_check.palette().color(QPalette.ColorGroup.Active,QPalette.ColorRole.ButtonText).name(QColor.NameFormat.HexRgb))
    '''
    @ActionButtonMixin.gl_scope.getter
    def gl_scope(self):
        return Resolution.Scope.Multi if self.__gl_check.checkState() == Qt.CheckState.Checked else None

class RestoreSelectButton(RestoreButtonMixin,AccentCustomPushButton):
    @override
    def make_resolution(self):
        res = super().make_resolution()
        sel = self.parent().selection
        if len(sel) == 0: return None
        res.r_path = sel[0]
        return res

class RestoreDialog(CoverSelectDialog):
    def __init__(self,book,hasNext,parent=None):
        self.hasNext = hasNext
        super().__init__(book,parent,prompt=f'Title {book.title} has multiple existing backups.')
        self.book = book
    @override
    def __init_prompt__(self,prompt):
        self.layout().addWidget(super().__init_prompt__(prompt))
        self.choices = QButtonGroup(self)
        self.skip = RestoreButton('Skip this title') if self.hasNext else ActionButton('Skip this title')
        self.skip.setCheckable(True)
        self.layout().addWidget(self.skip)
        self.choices.addButton(self.skip,RestoreStatus.Skip)
        self.skip.setChecked(True) # Ensure skip is checked by default
        self.choose = RestoreSelectButton('Manually select a backup to restore.')
        self.choose.setCheckable(True)
        self.choices.addButton(self.choose,RestoreStatus.Restore)
        return self.choose
    @override
    def __init_list__(self):
        self.choose.blayout.addWidget(super().__init_list__())
        self.viewer.setEnabled(False)
        self.choose.setFocusProxy(self.viewer) # Makes keyboard inputs change selection when button is toggled.
        '''
        p = self.viewer.palette()
        p.setColor(QPalette.ColorRole.Button,QColor('Red'))
        self.viewer.setPalette(p)
        '''
        self.choose.toggled.connect(self.viewer.setEnabled)
        return self.choose
    def __init_preview__(self):
        self.choose.blayout.addWidget(super().__init_preview__())
        self.preview.setEnabled(False)
        self.choose.toggled.connect(self.preview.setEnabled)
        return self.choose
    def make_resolution(self):
        #if self.choices.checkedId() is not -1: return self.choices.checkedButton().make_resolution()
        if self.result() == QDialog.DialogCode.Rejected: return RestoreResolution(Resolution.Scope.All,RestoreStatus.Abort,book=self.book.book_id)
        elif (action := self.choices.checkedId()) == -1: return None
        else: return self.choices.checkedButton().make_resolution()
        
