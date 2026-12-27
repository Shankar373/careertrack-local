import os
from playwright.sync_api import sync_playwright
url=os.environ['DEMO_TEST_URL']
def launch(p):
    return p.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],headless=True,
        args=['--no-sandbox','--disable-dev-shm-usage','--single-process','--disable-gpu'])
with sync_playwright() as p:
    browser=launch(p);page=browser.new_page(viewport={'width':1440,'height':900})
    errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
    page.goto(url);page.get_by_role('button',name='Start fictional demo').click()
    page.get_by_role('heading',name='Junior Developer').wait_for()
    page.locator('select[name=company]').select_option('Sample Studio')
    page.locator('select[name=role]').select_option('QA Trainee')
    page.locator('select[name=status]').select_option('Applied')
    page.get_by_role('button',name='Add application').click()
    row=page.locator('article').filter(has_text='QA Trainee')
    row.get_by_role('heading',name='QA Trainee').wait_for()
    row.get_by_role('button',name='Edit').click()
    page.locator('select[name=status]').select_option('Interview')
    page.get_by_role('button',name='Save changes').click()
    row.get_by_text('Interview',exact=True).wait_for()
    page.reload();row.get_by_text('Interview',exact=True).wait_for()
    page.get_by_label('Search',exact=True).fill('sample')
    assert page.locator('article').count()==1
    page.get_by_label('Search',exact=True).fill('')
    assert not errs,errs
    browser.close()
    browser=launch(p);other=browser.new_page(viewport={'width':390,'height':844})
    other.goto(url);other.get_by_role('button',name='Start fictional demo').click()
    other.get_by_role('heading',name='Junior Developer').wait_for()
    assert other.get_by_role('heading',name='QA Trainee').count()==0
    assert other.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    other.on('dialog',lambda d:d.accept())
    other.locator('article').get_by_role('button',name='Delete').click()
    other.get_by_role('heading',name='Junior Developer').wait_for(state='detached')
    other.get_by_role('button',name='End demo session').click()
    other.get_by_role('button',name='Start fictional demo').wait_for()
    print('PASS desktop and mobile browser, synthetic input, create/edit/filter/reload/delete, separate visitors and end session.')
    browser.close()
