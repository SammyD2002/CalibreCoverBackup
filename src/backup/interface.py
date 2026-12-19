from calibre_plugins.cover_backup.base import BackupStatus,Resolution
from calibre_plugins.cover_backup.base.interface import qsession_base
from calibre_plugins.cover_backup.backup import BackupResolution,BackupResult,session_backup,BackupTask
from typing import override
from qt.core import (Qt,QObject,pyqtSignal,QEventLoop)
from dataclasses import dataclass,field

@dataclass
class BackupResolutionRequest:
    book_id: int
    title: str
    authors: tuple[str,...]

@dataclass
class QBackupTask(BackupTask,QObject):
    sentPrompt: bool = field(kw_only=True,default=False)
    def __init__(self,book,parent=None):
        BackupTask.__init__(self,book)
        QObject.__init__(self,parent)
        book.setParent(self)

class ui_backup(session_backup,qsession_base):
    #initialized: bool = False
    '''
    def __init__(self,*args,**kwargs):
        #if len(args) == 1: args.insert(0,[])
        session_backup.__init__(self,*args,**kwargs)
        self.base_log = self.log
        self.log = LogPrefixWrapper(self.log,'WORKER: ',base_interval=ph.log._interval)
        QObject.__init__(self,parent)
        # Turn resolutions into a deque
        self.resolutions = deque(self.resolutions)
        self.task_queue = deque()
        # Used to store task where user aborted via dialog, and allows us to know when to QUIT.
        self.last_id = self.abortedAt = None
    '''
    @override
    def do_book(self,book_id=None):
        last_book = None
        self.log.debug(f'Starting book {book_id}')
        while last_book != self.last_id:
            if self.abort.isSet(): break
            t = super().do_book(book_id)
            if t is None:
                self.finishProcessing.emit()
                return
            last_book = t.book.book_id
            if t.status == BackupStatus.Pending: 
                self.log.debug('\tDid not get resolution, will return and wait for resolution...')
                self.task_queue.appendleft(t)
                return
            elif t.status == BackupStatus.Abort:
                self.log.debug('\tAborted!')
                self.abortedAt = t
            else:
                self.log.info(t.result_summary.summarize_full())
                if len(self.task_queue) > 0: continue
            break
        if last_book == self.last_id or self.abortedAt is not None or self.abort.isSet(): self.processingComplete.emit()
    
    @override
    def summarize_exit(self,count):
        total,ast = super().summarize_exit(count)
        # Add appropriate header.
        match(ast):
            case 2: return f'{self.abortedAt.result_summary.summarize_full()} via backup conflict dialog ({count}/{total} Title(s) Processed)',total,ast
            case 1: return f'Aborted via job manager ({count}/{total} Title(s) Processed)',total,ast # No + 1, as the task should be re-enqueued if abort is set
            case 0: return f'{total} Title(s) Processed',total,ast

    @override
    def summarize_results(self):
        count, base = super().summarize_results()
        hdr,total,ast = self.summarize_exit(count)
        base.insert(0,hdr)
        if ast > 0:
            base.append(f'UNPROCESSED:{("\n\t" + "\n\t".join([r.result_summary.summarize_brief() for r in self.task_queue])) if len(self.task_queue) > 0 else " NONE!"}')
            self.task_queue.clear()
        return count,total,base

    @override
    def _find_resolution(self, task):
        super()._find_resolution(task)
        if task.status == BackupStatus.Pending and not task.sentPrompt:
            self.needsResolution.emit(task.book.book_id) # Send signal to trigger prompt
            task.sentPrompt = True
        return task

    @override
    def _make_task(self,book_id):
        '''
        If book_id is valid but a task is enqueued, put the book_id to the back of the queue and return the task at the front of the queue.
        If book_id is NOT valid and a task is enqueued, pop and return the enqueued task.
        If book_id is valid and no task is enqueued, create and return a task for the book.
        If book_id is not valid and no task is enqueued, we are done here.
        '''
        tsk = None if book_id is None else QBackupTask(self.book_factory(book_id),parent=self)
        if len(self.task_queue) == 0: return tsk # Returns the new task or None if the book id was not valid.
        if tsk is not None: self.task_queue.append(tsk) # Push the new task if created from valid book id.
        return self.task_queue.popleft()


def execute_session(ids, book_factory,resolutions=[],*,log,notifications,abort,prompt):
    l = QEventLoop(None)
    # Modes, Factory, KWARGS
    # Skip by default for now.
    log.debug('WORKER: Initializing ui_backup instance...')
    log.debug('MRO:',ui_backup.mro())
    s = ui_backup(resolutions,book_factory,log=log,notifications=notifications,abort=abort,parent=l,prompt=prompt)
    s.log.debug('Setting prompt handler in ui_backup instance...')
    #s.prompt_handler = prompt
    s.destroyed.connect(l.exit)
    s.last_id = ids[-1]
    s.log.debug('Emitting signals for ui_backup queue')
    for i in ids: s.doBook.emit(i)
    s.log.debug('Starting event loop...')
    l.exec()
    s.log.debug('Finished event loop...')
