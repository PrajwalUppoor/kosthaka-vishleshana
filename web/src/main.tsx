import '@fontsource-variable/instrument-sans/wght.css'
import '@fontsource-variable/source-serif-4/opsz.css'
import { createRoot } from 'react-dom/client'
import { createBrowserRouter, Link, NavLink, Outlet, RouterProvider, ScrollRestoration } from 'react-router-dom'
import { AccountPage, RecoverAccount, SignIn, SignUp } from './Account'
import { Library } from './Library'
import { Matching } from './Matching'
import { EditPerson, NewPerson } from './PersonForm'
import { PersonPage } from './PersonPage'
import './styles.css'
import { Provider, useAccount } from './ui'

const ICONS = {
  people: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-8 8c0-3.3 3.6-6 8-6s8 2.7 8 6',
  matching: 'M9 17A5 5 0 1 0 9 7a5 5 0 0 0 0 10Zm6 0a5 5 0 1 0 0-10 5 5 0 0 0 0 10Z',
  account: 'M7 11V8a5 5 0 0 1 10 0v3M5 11h14v9H5Z',
}
const Icon = ({ name }: { name: keyof typeof ICONS }) => <svg viewBox="0 0 24 24" width="24" height="24" fill="none"
  stroke="currentColor" strokeWidth="1.75" aria-hidden="true"><path d={ICONS[name]} /></svg>

function Header() {
  const { accounts, username } = useAccount()
  return <header className="site">
    <Link className="brand" to="/">Jyotish</Link>
    <nav aria-label="Main">
      <NavLink to="/" end><Icon name="people" />People</NavLink>
      <NavLink to="/matching"><Icon name="matching" />Matching</NavLink>
      {accounts && <NavLink className="mine" to={username ? '/account' : '/sign-in'}>
        <Icon name="account" />{username ? 'Account' : 'Sign in'}</NavLink>}
    </nav>
  </header>
}

/** The licence of the Swiss Ephemeris asks a public site to offer its source. */
function Footer() {
  return useAccount().accounts && <footer className="site-foot">
    <a href="https://github.com/PrajwalUppoor/kosthaka-vishleshana">Source code</a>
  </footer>
}

const Shell = () => <Provider><Header /><Outlet /><Footer /><ScrollRestoration /></Provider>
const NotFound = () => <main className="page"><h1>Page not found</h1><p><Link to="/">Go to people</Link></p></main>
const Broken = () => <main className="page">
  <h1>This page could not be shown</h1><p>Your saved people are safe. <a href="/">Go to people</a></p>
</main>

const router = createBrowserRouter([{
  element: <Shell />, errorElement: <Broken />, children: [
    { path: '/', element: <Library /> },
    { path: '/matching', element: <Matching /> },
    { path: '/sign-in', element: <SignIn /> },
    { path: '/sign-up', element: <SignUp /> },
    { path: '/recover', element: <RecoverAccount /> },
    { path: '/account', element: <AccountPage /> },
    { path: '/people/new', element: <NewPerson /> },
    { path: '/people/:id/edit', element: <EditPerson /> },
    { path: '/people/:id/:tab?', element: <PersonPage /> },
    { path: '*', element: <NotFound /> },
  ],
}])
createRoot(document.getElementById('root')!).render(<RouterProvider router={router} />)
