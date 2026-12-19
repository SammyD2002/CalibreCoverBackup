from . import session_base
from calibre_plugins.cover_backup.ui import LogPrefixWrapper
from qt.core import (Qt,QObject,pyqtSignal)
from collections import deque
class qsession_base(session_base,QObject):
    doBook = pyqtSignal(int) # Emitted to tell us to process a book by connecting it to do_book.
    needsResolution = pyqtSignal(int) # Connected to QObject on main thread used to trigger prompts. (id)
    processingComplete = pyqtSignal() # Emitted when processing is complete or aborted by user dialog response, will print final summary to log.
    jobComplete = pyqtSignal() # Emitted after final summary is printed, will initiate teardown.
    def __init__(self,*args,**kwargs):
        parent,ph = kwargs.pop('parent',None),kwargs.pop('prompt') 
        print(len(args),args)
        print(len(kwargs),kwargs)
        session_base.__init__(self,*args,**kwargs)
        self.base_log = self.log
        self.log = LogPrefixWrapper(self.log,'WORKER: ',base_interval=ph.log._interval)
        QObject.__init__(self,parent)
        # Turn ow_modes into a deque
        self.resolutions = deque(self.resolutions)
        self.task_queue = deque()
        # Used to store task where user aborted via dialog, and allows us to know when to QUIT.
        self.last_id = self.abortedAt = None
        self.doBook.connect(self.do_book,Qt.ConnectionType.QueuedConnection)
        self.processingComplete.connect(self.finishSession)
        self.jobComplete.connect(self.deleteLater, Qt.ConnectionType.QueuedConnection)
        self.prompt_handler = ph

    @property
    def prompt_handler(self):
        return self.__phandler

    @prompt_handler.setter
    def prompt_handler(self,ph):
        assert ph is not None
        self.__phandler = ph
        self.needsResolution.connect(ph.getResolution,Qt.ConnectionType.QueuedConnection)
        self.destroyed.connect(ph.deleteLater,Qt.ConnectionType.DirectConnection)
        self.app_exit = ph.exit_event
        ph.appExit.connect(self.terminateSession)
        ph.resolutionReached.connect(self.recieveResolution,Qt.ConnectionType.QueuedConnection)

    def recieveResolution(self, br):
        #br = BackupResolution(scope,action,book_id=book_id,paths=paths)
        self.log.debug('Recieved Resolution',br)
        if br.isGlobal(): self.resolutions.append(br)
        else: self.resolutions.insert(0,br)
        self.do_book()

    def handleDialogAbort(self, t):
        self.abortedAt = t
    
    def finishSession(self):
        c,b,results = self.summarize_results()
        self.base_log.info('\n'.join(['SUMMARY:'] + results))
        self.jobComplete.emit()

    def terminateSession(self):
        self.deleteLater()
    
    def summarize_exit(self,count):
        '''
        Computes total books processed using parameter count.
        Count is from return value of summarize_results
        '''
        if self.abortedAt is not None: return len(self.task_queue) + 1 + count,2 #base.insert(0, f'Aborted via backup conflict dialog ({count}/{(total := len(self.task_queue) + 1 + count)} Title(s) Processed)')
        elif self.abort.isSet(): return len(self.task_queue) + count, 1 #base.insert(0, f'Aborted via job manager ({count}/{(total := len(self.task_queue) + count)} Title(s) Processed)') # No + 1, as the task should be re-enqueued if abort is set
        else: return count,0
