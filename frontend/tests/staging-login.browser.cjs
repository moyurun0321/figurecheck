// Only run with local mock settings. No credentials or actual email deliveries.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const base = process.env.FIGURECHECK_PREVIEW || 'http://127.0.0.1:8789';
assert(['localhost','127.0.0.1'].includes(new URL(base).hostname));
async function check(browser,width) {
  const page = await browser.newPage({viewport:{width,height:820},hasTouch:width<500});
  const emails = [], errors = [];
  page.on('pageerror', e=>errors.push(e.message));
  page.setDefaultTimeout(6000);
  await page.route('**/*', async route=>{
    const request=route.request();
    const url=new URL(request.url());
    if(url.origin===base && !url.pathname.startsWith('/help/')) return route.continue();
    if(url.origin==='https://example.supabase.co' && url.pathname==='/auth/v1/otp'){
      emails.push({body:request.postDataJSON(),redirect:url.searchParams.get('redirect_to')});
      return route.fulfill({json:{}});
    }
    await route.abort();
  });
  await page.goto(base+'/app?signin=ai');
  const input=page.getByLabel('Test account email');
  const send=page.getByRole('button',{name:'Send sign-in link'});
  await input.waitFor();
  await input.fill('not-an-address');
  await send.click();
  assert.equal(emails.length,0);
  await input.fill('tester@example.org');
  await input.press('Enter');
  await page.getByText(/Check your email and open the link/).waitFor();
  assert.equal(emails.length,1);
  assert.equal(emails[0].body.email,'tester@example.org');
  assert.equal(emails[0].body.create_user,false);
  assert.equal(emails[0].redirect,base+'/auth/callback');
  assert.equal(await page.locator('.save-account-row').evaluate(el=>el.scrollWidth<=el.clientWidth+1),true);
  assert.deepEqual(errors,[]);
  await page.close();
  console.log('Staging email sign-in passed',width);
}
(async()=>{
  const browser = await chromium.launch({channel:process.env.FIGURECHECK_BROWSER || 'chrome'});
  try { for(const width of [1280,390]) await check(browser,width); }
  finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
