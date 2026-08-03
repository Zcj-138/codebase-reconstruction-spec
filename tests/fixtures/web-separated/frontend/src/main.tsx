import React from 'react';
import { createRoot } from 'react-dom/client';
import { createBrowserRouter, RouterProvider } from 'react-router-dom';
const LoginPage = () => <main>Login</main>;
const router = createBrowserRouter([{ path: '/login', element: <LoginPage /> }]);
createRoot(document.getElementById('root')!).render(<RouterProvider router={router} />);
