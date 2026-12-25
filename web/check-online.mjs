// Browser check of the hosted app: guests, accounts and phones. Usage: node check-online.mjs <url> <screenshot folder> [sizes, such as wide,phone]
// Run the app with JYOTISH_HOST=localhost and a throwaway JYOTISH_DATA_DIR. It makes and deletes test accounts.
import { chromium, webkit } from 'playwright-core'

const [url, shots, only] = process.argv.slice(2)
const problems = []
const expect = (ok, what) => { console.log(ok ? 'ok  ' : 'FAIL', what); if (!ok) problems.push(what) }
// SAFARI=1 checks in Safari's engine instead, which signs in only over https (npx playwright-core install webkit), or name its program file
const safari = process.env.SAFARI
const browser = await (safari ? webkit.launch(safari === '1' ? {} : { executablePath: safari }) : chromium.launch({ channel: 'chrome' }))
// When a step never comes, say what was on the screen and still being fetched, and leave no browser behind
const waiting = new Set()
const follow = page => page.on('request', r => waiting.add(r)).on('requestfinished', r => waiting.delete(r)).on('requestfailed', r => waiting.delete(r))
process.on('uncaughtException', async e => {
  console.log('STOPPED', e.message.split('\n')[0], (e.stack.match(/check[\w-]*\.mjs:\d+/) ?? [''])[0])
  for (const p of browser.contexts().flatMap(c => c.pages())) {
    const text = await p.evaluate(() => [document.readyState, ...performance.getEntriesByType('resource').slice(-4).map(r => r.name.replace(location.origin, '')), document.body?.innerText.replace(/\s+/g, ' ').slice(0, 700)].join(' | '), null).catch(x => x.message)
    console.log('  ', p.url(), text)
    await p.screenshot({ path: `${shots}/stopped.png`, timeout: 5000 }).catch(() => {})
  }
  console.log('   still being fetched:', [...waiting].map(r => r.url()).join(' ') || 'nothing')
  console.log(problems.join('\n'))
  await browser.close()
  process.exit(1)
})
const stamp = Date.now().toString(36)

for (const [size, width, height] of [['wide', 1280, 900], ['phone', 390, 844], ['small', 360, 640], ['tiny', 320, 568]].filter(([size]) => !only || only.split(',').includes(size))) {
  const phone = width < 600
  const open = async () => {
    const context = await browser.newContext({ ignoreHTTPSErrors: Boolean(safari), viewport: { width, height }, isMobile: phone, hasTouch: phone, deviceScaleFactor: phone ? 2 : 1 })
    const page = await context.newPage()
    follow(page)
    page.on('pageerror', e => problems.push(`${size} error: ${e.message}`))
    page.on('console', m => { if (m.type() === 'error' && !(safari && /Refused to apply a stylesheet/.test(m.text())) && !/40[139]|422/.test(m.text())) problems.push(`${size} console: ${m.text()}`) })
    await page.goto(url)
    return page
  }
  const page = await open()
  const look = async (name, p = page) => {
    await p.evaluate(() => document.fonts.ready)
    const wide = await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
    expect(wide <= 0, `${size} ${name}: no sideways scroll`)
    if (phone) {
      const small = await p.evaluate(() => [...document.querySelectorAll('button, a.button, nav a, input, select, summary, .toc-select select')]
        .filter(e => !e.matches('.term, .cell, .link, .check input, .grid-centre a') && e.checkVisibility())
        .map(e => [e.getBoundingClientRect(), e]).filter(([r]) => r.width && r.height < 40).map(([r, e]) => `${e.textContent.trim().slice(0, 20) || e.id} ${Math.round(r.height)}px`))
      expect(small.length === 0, `${size} ${name}: everything is big enough to tap ${small.slice(0, 4)}`)
      const tiny = await p.evaluate(() => [...document.querySelectorAll('input, select, textarea')].filter(e => parseFloat(getComputedStyle(e).fontSize) < 16).length)
      expect(tiny === 0, `${size} ${name}: typing does not make an iPhone zoom in`)
    }
    await p.screenshot({ path: `${shots}/${size}-${name}.png` })
  }
  const main = (name, p = page) => p.getByRole('navigation', { name: 'Main' }).getByRole('link', { name })
  const tab = name => page.getByRole('navigation', { name: 'Chart views' }).getByRole('link', { name }).click()
  const fill = async (name, date, p = page) => {
    await p.getByLabel('Name').fill(name)
    await p.getByLabel('Birth date').fill(date)
    await p.getByLabel('Hour').fill('12')
    await p.getByLabel('Minute').fill('00')
    await p.getByRole('button', { name: 'PM', exact: true }).click()
    await p.getByLabel('Birthplace').fill('banglore')
    await p.getByRole('option').filter({ hasText: 'Karnataka' }).first().click()
  }

  // A guest reads a chart without an account
  await page.getByRole('heading', { name: 'Read a birth chart' }).waitFor()
  await page.getByText('The sky today').waitFor()
  await look('guest')
  await fill('Guest One', '1 Jan 2000')
  await look('guest-form')
  await page.getByRole('button', { name: 'Open chart' }).click()
  await page.locator('.lines').waitFor()
  expect(await page.getByText(/^Not saved\./).isVisible(), `${size}: an unsaved chart says so`)
  await look('chart')
  await page.getByRole('button', { name: 'North Indian' }).click()
  await page.locator('.north-chart').scrollIntoViewIfNeeded()
  const chart = await page.locator('.north-chart').boundingBox()
  expect(chart.width > Math.min(width - 40, 500), `${size}: the North Indian chart is big enough to read (${Math.round(chart.width)}px)`)
  await look('north')
  await page.getByRole('button', { name: 'South Indian' }).click()
  const cut = await page.locator('.grid-centre').evaluate(e => e.scrollHeight - e.clientHeight)
  expect(cut <= 0, `${size}: the chosen house is not cut off`)
  await page.getByRole('button', { name: 'Share a card' }).click()
  await page.locator('.share img').waitFor()
  await look('share')
  await page.getByRole('dialog').getByRole('button', { name: 'Close' }).click()
  for (const [name, ready, part] of [['So far', '.dated'], ['What’s ahead', '.plot'], ['Life areas', '.chapter'], ['Layers', '.layer-list'], ['Ask', '.ask form'], ['Today', '.varga-reading .statement'], ['Details', '.chapter'],
    ['Details', '.varga-reading .statement', 'Divisional charts'], ['Details', '.sub-periods em', 'All periods'], ['Details', '.points', 'Workings']]) {
    if (!part) await tab(name)
    else await page.getByRole('navigation', { name: 'Details' }).getByRole('link', { name: part }).click()
    await page.locator(ready).first().waitFor({ state: 'attached' })
    await page.waitForTimeout(150)
    for (const e of await page.locator('nav.tabs .active, nav.filters .active').all()) {
      const seen = await e.evaluate(e => { const r = e.getBoundingClientRect(); return r.left >= -1 && r.right <= innerWidth + 1 })
      expect(seen, `${size}: ${part ?? name} is in view among its tabs`)
    }
    expect(await page.getByText(/^Not saved\./).isVisible(), `${size}: ${part ?? name} still says the chart is not saved`)
    await look((part ?? name).toLowerCase().replace(/\W+/g, '-'))
  }
  if (phone) {
    await tab('Details')
    await page.locator('.chapter').nth(5).scrollIntoViewIfNeeded()
    await page.evaluate(() => scrollBy(0, 2500))
    await page.waitForTimeout(300)
    const at = await page.evaluate(() => [document.querySelector('.tabs').getBoundingClientRect().top, innerHeight - document.querySelector('.site nav').getBoundingClientRect().bottom])
    expect(Math.abs(at[0]) < 1 && Math.abs(at[1]) < 1, `${size}: tabs stay at the top and main links at the bottom (${at})`)
    await look('reading-scrolled')
  }
  await page.reload()
  await page.getByRole('heading', { level: 1, name: 'Guest One' }).waitFor()
  await tab('You')
  await page.getByRole('link', { name: 'Edit birth details' }).click()
  await page.getByLabel('Name').fill('Guest Renamed')
  await page.getByRole('button', { name: 'Update chart' }).click()
  await page.getByRole('heading', { level: 1, name: 'Guest Renamed' }).waitFor()
  await main('Home').click()
  await fill('Guest Two', '5 May 1998')
  await page.getByRole('button', { name: 'Open chart' }).click()
  await page.locator('.lines').waitFor()
  await main('Matching').click()
  await page.getByLabel('Bride').selectOption({ label: 'Guest Renamed (not saved)' })
  await page.getByLabel('Groom').selectOption({ label: 'Guest Two (not saved)' })
  await page.locator('.score').waitFor()
  await look('matching')

  // They make an account and keep one of the charts
  await main('Home').click()
  await page.getByRole('link', { name: /Guest Renamed/ }).click()
  await page.getByRole('link', { name: 'Sign in to save' }).click()
  await look('sign-in')
  await page.getByRole('link', { name: 'Create an account' }).click()
  await page.getByRole('heading', { name: 'Create an account' }).waitFor()
  await page.getByRole('button', { name: 'Create account' }).click()
  expect(await page.getByText('Enter the username').isVisible(), `${size}: a missing username is explained`)
  const username = `t-${size}-${stamp}`, password = 'a long enough one'
  await page.getByLabel('Username').fill(username.toUpperCase())
  await page.getByLabel('Password', { exact: true }).fill('short')
  await page.getByRole('button', { name: 'Create account' }).click()
  await page.locator('#password-error').waitFor()
  await look('sign-up')
  await page.getByLabel('Password', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Create account' }).click()
  await page.locator('.code').waitFor()
  const code = await page.locator('.code').innerText()
  await look('recovery-code')
  await page.getByRole('button', { name: 'I have kept it' }).click()
  await page.getByRole('button', { name: 'Save this person' }).click()
  await page.getByRole('button', { name: 'Delete' }).waitFor()
  expect(await page.getByText(/^Not saved\./).count() === 0, `${size}: signing up returns to the chart and saves it`)
  const saved = page.url()
  await main('People').click()
  await page.getByRole('heading', { name: 'People' }).waitFor()
  expect(await page.locator('.people li').count() === 2, `${size}: one saved and one unsaved`)
  await look('people')
  const thumbs = await page.locator('.mini').evaluateAll(all => all.map(e => e.getBoundingClientRect().width))
  expect(thumbs.length > 0 && thumbs.every(w => w < 60), `${size}: the small charts beside names are small (${thumbs})`)

  // Signed in, a chart can still be opened without saving
  await page.getByRole('link', { name: 'Add a person' }).click()
  await fill('Not Kept', '2 Feb 2001')
  await look('form')
  await page.getByRole('button', { name: 'Open without saving' }).click()
  await page.getByText(/^Not saved\./).waitFor()
  await page.getByRole('button', { name: 'Discard' }).click()
  await page.getByRole('heading', { name: 'People' }).waitFor()
  expect(await page.getByText('Not Kept').count() === 0, `${size}: a discarded chart is gone`)

  // Another visitor cannot open it, and the owner can from another device
  const other = await open()
  await other.goto(saved)
  await other.getByText('Sign in to use saved people').waitFor()
  await other.getByRole('alert').getByRole('link', { name: 'Sign in' }).click()
  await other.getByLabel('Username').fill(username)
  await other.getByLabel('Password', { exact: true }).fill('the wrong password')
  await other.getByRole('button', { name: 'Sign in' }).click()
  await other.getByText('The username or password is not right').waitFor()
  await other.getByRole('link', { name: 'Use your recovery code' }).click()
  await other.getByRole('heading', { name: 'Set a new password' }).waitFor()
  await other.getByLabel('Username').fill(username)
  await other.getByLabel('Recovery code').fill(code.toLowerCase())
  await other.getByLabel('New password').fill('a brand new one')
  await other.getByRole('button', { name: 'Set password' }).click()
  await other.getByRole('button', { name: 'I have kept it' }).click()
  await other.getByRole('heading', { level: 1, name: 'Guest Renamed' }).waitFor()
  expect(true, `${size}: the recovery code opens the account and returns to the chart`)
  await main('Account', other).click()
  await look('account', other)
  await other.getByRole('button', { name: 'Change password' }).click()
  await other.getByLabel('Current password').fill('a brand new one')
  await other.getByLabel('New password').fill(password)
  await other.getByRole('button', { name: 'Save new password' }).click()
  await other.getByText('Password changed').waitFor()
  await other.getByRole('button', { name: 'Sign out' }).click()
  await other.getByRole('heading', { name: 'Read a birth chart' }).waitFor()

  // The first device was signed out by the recovery; its saved person needs a sign-in again
  await page.goto(saved)
  await page.getByText('Sign in to use saved people').waitFor()
  await page.getByRole('alert').getByRole('link', { name: 'Sign in' }).click()
  await page.getByLabel('Username').fill(username)
  await page.getByLabel('Password', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Sign in' }).click()
  await page.getByRole('heading', { level: 1, name: 'Guest Renamed' }).waitFor()
  await main('Account').click()
  await page.getByRole('button', { name: 'Delete account' }).click()
  await page.getByLabel('Current password').fill(password)
  await page.getByRole('button', { name: 'Delete account and saved people' }).click()
  await page.getByRole('heading', { name: 'Read a birth chart' }).waitFor()
  expect(await page.locator('.people li').count() === 0, `${size}: deleting the account clears everything`)
  await page.context().close()
  await other.context().close()
}
await browser.close()
console.log(problems.length ? `\n${problems.length} problems\n${problems.join('\n')}` : '\nAll online checks passed')
process.exit(problems.length ? 1 : 0)
