import asyncio, sys
sys.path.insert(0, '.')
from app.config.settings import get_settings
from app.brain.orchestrator import Orchestrator

async def go():
    o = Orchestrator(get_settings())
    await o.setup()
    note = o._lock.observe('MOON love you 3000')
    print('UNLOCK_NOTE:', note)
    res = await o._tools.run('system_info', {}, agent=None)
    out = getattr(res, 'output', None) if isinstance(res, object) else res
    out = out or ''
    print('SYSTEM_INFO:', out)
    assert 'linux' in out, 'NO linux in output'
    print('OK')
    await o.teardown()

if __name__ == '__main__':
    asyncio.run(go())
