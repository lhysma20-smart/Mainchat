"""테스트가 로컬 실서비스 .env/키/DB를 읽지 못하게 합니다."""
import os
import tempfile

os.environ['PYTHON_DOTENV_DISABLED'] = '1'
_test_dir = tempfile.mkdtemp(prefix='maeum-pytest-')
os.environ.setdefault('DATA_DIR', _test_dir)
os.environ.setdefault('DATABASE_URL', 'sqlite:///' + _test_dir.replace('\\', '/') + '/pytest.db')
os.environ.setdefault('AI_MODE', 'mock')
