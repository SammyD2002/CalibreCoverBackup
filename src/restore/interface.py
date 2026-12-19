from . import session_restore,RestoreResult,RestoreTask
from collections import deque
from qt.core import (QObject)
@dataclass
class QRestoreTask(RestoreTask,QObject):
    sentPrompt: bool = field(kw_only=True,default=False)
    def __init__(self,book,parent=None):
        RestoreTask.__init__(self,book)
        QObject.__init__(self,parent)
        book.setParent(self)

class ui_restore(session_restore,QObject):
    # Signals
    def __init__(self,*args,**kwargs):
        parent,ph = kwargs.pop('parent',None),kwargs.pop('prompt')
        if len(args) == 1: args.insert(0,[])
        session_restore.__init__(self,*args,**kwargs)
