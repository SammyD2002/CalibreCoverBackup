test_dialog :
	python ./tests/test_model.py
gui : install
	calibre-debug -g
cli : cli_backup cli_restore
cli_backup : install
	calibre-debug -r 'Cover Backup Plugin' b 1 2
cli_restore : install
	calibre-debug -r 'Cover Backup Plugin' r 1 2
install :
	calibre-customize -b ./src/
