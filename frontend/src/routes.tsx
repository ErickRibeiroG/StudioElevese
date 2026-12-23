import { createBrowserRouter } from "react-router";

import { Layout } from "./components/Layout.tsx";
import { NotFoundPage } from "./components/NotFoundPage.tsx";
import { BookingPage } from "./features/booking/BookingPage.tsx";
import { HomePage } from "./features/services/HomePage.tsx";

export const router = createBrowserRouter([
  {
    element: <Layout />,
    children: [
      { index: true, element: <HomePage /> },
      { path: "agendar", element: <BookingPage /> },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
]);
