import '@fontsource-variable/instrument-sans/wght.css'
import '@fontsource-variable/source-serif-4/opsz.css'
import { createRoot } from 'react-dom/client'
import { createBrowserRouter, Link, NavLink, Outlet, RouterProvider, ScrollRestoration } from 'react-router-dom'
import { Library } from './Library'
import { Matching } from './Matching'
import { EditPerson, NewPerson } from './PersonForm'
import { PersonPage } from './PersonPage'
import './styles.css'
import { Provider } from './ui'

function Shell() {
  return <Provider>
    <header className="site">
      <Link className="brand" to="/">Jyotish</Link>
      <nav aria-label="Main"><NavLink to="/" end>People</NavLink><NavLink to="/matching">Matching</NavLink></nav>
    </header>
    <Outlet />
    <ScrollRestoration />
  </Provider>
}
const NotFound = () => <main className="page"><h1>Page not found</h1><p><Link to="/">Go to people</Link></p></main>
const Broken = () => <main className="page">
  <h1>This page could not be shown</h1><p>Your saved people are safe. <a href="/">Go to people</a></p>
</main>

const router = createBrowserRouter([{
  element: <Shell />, errorElement: <Broken />, children: [
    { path: '/', element: <Library /> },
    { path: '/matching', element: <Matching /> },
    { path: '/people/new', element: <NewPerson /> },
    { path: '/people/:id/edit', element: <EditPerson /> },
    { path: '/people/:id/:tab?', element: <PersonPage /> },
    { path: '*', element: <NotFound /> },
  ],
}])
createRoot(document.getElementById('root')!).render(<RouterProvider router={router} />)
