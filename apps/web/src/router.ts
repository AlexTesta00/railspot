import {
  createRouter,
  createWebHistory,
  type RouteRecordRaw,
  type Router,
  type RouterHistory,
} from "vue-router";

import { i18n, type MessageSchema } from "@/i18n";
import HomeView from "@/views/HomeView.vue";

type PageTitle = keyof MessageSchema["pageTitle"];

declare module "vue-router" {
  interface RouteMeta {
    /** Key under `pageTitle` of the document title: every page needs one (WCAG 2.4.2). */
    title: PageTitle;
  }
}

export const routes: readonly RouteRecordRaw[] = [
  { path: "/", name: "home", component: HomeView, meta: { title: "home" } },
  {
    path: "/stazioni",
    name: "stations",
    component: () => import("@/views/StationSearchView.vue"),
    meta: { title: "stations" },
  },
  {
    path: "/treni",
    name: "trains",
    component: () => import("@/views/TrainSearchView.vue"),
    meta: { title: "trains" },
  },
  {
    path: "/coincidenze",
    name: "connections",
    component: () => import("@/views/ConnectionsView.vue"),
    meta: { title: "connections" },
  },
  {
    path: "/privacy",
    name: "privacy",
    component: () => import("@/views/PrivacyView.vue"),
    meta: { title: "privacy" },
  },
  {
    path: "/stazioni/:id",
    name: "station",
    component: () => import("@/views/StationView.vue"),
    meta: { title: "station" },
  },
  {
    path: "/:pathMatch(.*)*",
    name: "not-found",
    component: () => import("@/views/NotFoundView.vue"),
    meta: { title: "notFound" },
  },
];

/**
 * Create the application router and keep the document title in sync with the current page.
 *
 * @param history - Navigation history; tests pass a memory history.
 */
export function createAppRouter(
  history: RouterHistory = createWebHistory(import.meta.env.BASE_URL),
): Router {
  const router = createRouter({ history, routes });
  router.afterEach((to) => {
    document.title = i18n.global.t(`pageTitle.${to.meta.title}`);
  });
  return router;
}
