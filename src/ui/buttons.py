from qt.core import (QPushButton,QPalette,QVBoxLayout,QHBoxLayout,QLabel,Qt,QEvent,QStyle,QWidget,QIcon,QStandardItem,QStandardItemModel,QSize,QSizePolicy)
from functools import partial
from typing import override
class AccentPushButton(QPushButton):
    '''
    Subclass of QPushButton that uses the current theme's accent color to indicate a button is checked
    '''
    def __init__(self,*args):
        super().__init__(*args)
        self.toggled.connect(self.toggleButtonPalette)
    # Get button palette but set button color to accent color. Used to get the correct palette when button is toggled.
    def checkedPalette(self,rb=QPalette.ColorRole.Button,rc=QPalette.ColorRole.Accent): return ((p := self.palette()), p.setColor(rb,p.color(rc)))[0]
    # Sets palette to checkedPalette if checked, empty (default) palette otherwise.
    def toggleButtonPalette(self,checked): self.setPalette(self.checkedPalette() if checked else QPalette())

class CustomPushButton(QPushButton):
    '''
    Custom Subclass uses a QLayout (or subclass) to hold the button's label and allow other widgets to be added.
    Now also contains logic to allow for separate label and non-label widgets to be added.
    '''
    class BuddyLabel(QLabel):
        '''
        Used to activate check buddy check if label is clicked.
        '''
        @override
        def mousePressEvent(self,event):
            if self.buddy() is not None: self.buddy().toggle()
            super().mousePressEvent(event)

    @staticmethod
    def __parse_args__(args,parent):
        # Derive parent arg; throw error if parent in *args and kwargs.
        if len(args) > 0:
            if isinstance(args[-1],QWidget):            
                if parent is not None: raise TypeError('Multiple parent widgets passed to constructor')
                return args[:-1],args[-1]
            elif args[-1] is None: return args[:-1],parent
        return args,parent
    
    def __init__(self,*args,parent=None,layout_cls=QVBoxLayout):
        # Use Qt.WidgetAttribute.WA_NoMousePropagation if I can find a way to connect toggled to setAttribute with default args
        args,parent = self.__parse_args__(args,parent)
        self.__icn,self.__icsm = QIcon(),QSize()
        # Throw exception if bad # args (post derivation)
        if len(args) > 2 or len(args) == 0: raise TypeError(f'Bad number of args {len(args)} passed to CustomPushButton constructor!')
        # Initialize widget,layout,and sub-layouts
        QPushButton.__init__(self,parent),self.setLayout(lay := layout_cls()),self.__init_label__(),self.__init_body__(layout_cls)
        if len(args) >= 2: self.setIcon(args[1])
        if len(args) >= 1: self.setText(self.tr(args[0]))
        #self.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.ApplicationExit))
        self.toggled.connect(self.toggleTransparency)

    @property
    def body_widgets(self): return (wd for wd in self.children() if wd.isWidgetType() and self.llayout.indexOf(wd) == -1)

    @property
    def label_widgets(self): return (wd for wd in self.children() if wd.isWidgetType() and self.llayout.indexOf(wd) != -1)
    
    def _add_label_widget(self,w):
        self.llayout.addWidget(w),w.setParent(self)
        if hasattr(w,'setBuddy'): w.setBuddy(self)
        return w

    def _add_body_widget(self,w):
        self.blayout.addWidget(w)
        if w.parent() is None: w.setParent(self)
        return w

    def __init_body__(self,layout_cls):
        self.blayout = layout_cls()
        self.blayout.setEnabled(self.isChecked()),self.layout().addLayout(self.blayout)
        #self.blayout.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def __init_label__(self):
        '''
        Initializes label components.
            Ensures default state is not disabled using _add_label_widget()
            Sets visibility to false. Will be set to True if text/icon is added.
        '''
        self.llayout = QHBoxLayout()
        # Initialize icon and text label; make both invisible.
        self.__icl,self.__txl = self._add_label_widget(QLabel()),self._add_label_widget(QLabel())
        self.__icl.setVisible(False),self.__txl.setVisible(False)
        # Finalize label layout widget.
        self.llayout.addStretch(),self.layout().addLayout(self.llayout)
    
    def toggleTransparency(self,state):
        # This function enables/disables child widgets on check/uncheck.
        for w in self.body_widgets: w.setEnabled(state),w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, not state)
    
    @override
    def setIconSize(self,size):
        if self.__icn is not None:
            if size.isValid(): self.__icl.setPixmap(self.__icn.pixmap(size)) # Scale icon to set icon size if size manually passed.
            else: (th := self.__txl.fontMetrics().height()), self.__icl.setPixmap(self.__icn.pixmap(QSize(th,th))) # Scale icon to text height if not manually passed.
        self.__icsm = size
    # QPushButton Overrides    
    @override
    def iconSize(self): return self.__icl.pixmap().size()
    @override
    def setIcon(self,icon): self.__icn.swap(icon),self.setIconSize(QSize()),self.__icn.setVisible(self.__icn.isValid())
    @override
    def text(self): return None if self.__txl is None else self.__txl.text()
    @override
    def setText(self,txt):
        self.__txl.setText(txt),self.__txl.setVisible(txt is not None)
        if not self.__icsm.isValid(): self.setIconSize(QSize())
    # QObject/QWidget Overrides
    @override
    def childEvent(self,event):
        # Ensures body widgets are enrolled based on our check state.
        if event.added() and (c := event.child()) in self.body_widgets:
            cs = self.isChecked()
            c.setEnabled(cs),c.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, not cs)
        return super().childEvent(event)
    @override
    def sizeHint(self): return super().sizeHint() if (lay := self.layout()) is None else lay.sizeHint()

# Adds accent to a custom push button
class AccentCustomPushButton(AccentPushButton,CustomPushButton):
    '''
    Overrides palette behavoir such that children retain their button colors.
    '''
    @override
    def toggleButtonPalette(self,checked):
        if checked and self.layout() is not None and (lay := self.blayout) is not None:
            cws = [None if (pw := p.widget()) is None else pw.palette().color(QPalette.ColorRole.Button) for p in [lay.itemAt(ci) for ci in range(lay.count())]]
            super().toggleButtonPalette(checked)
            # Restore the child widget colors
            for ci in range(lay.count()):
                if cws[ci] is None: continue
                wp = (w := lay.itemAt(ci).widget()).palette()
                wp.setColor(QPalette.ColorRole.Button,cws[ci])
                w.setPalette(wp)
        else: super().toggleButtonPalette(checked)
