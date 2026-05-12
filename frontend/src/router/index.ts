import { createRouter, createWebHistory } from "vue-router";
import { useAuthStore } from "@/stores/auth";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/login",
      name: "login",
      component: () => import("@/views/LoginView.vue"),
      meta: { guest: true },
    },
    {
      path: "/register",
      name: "register",
      component: () => import("@/views/RegisterView.vue"),
      meta: { guest: true },
    },
    {
      path: "/",
      name: "dashboard",
      component: () => import("@/views/DashboardView.vue"),
      meta: { requiresAuth: true },
    },
    {
      path: "/tasks",
      name: "tasks",
      component: () => import("@/views/TaskListView.vue"),
      meta: { requiresAuth: true },
    },
    {
      path: "/tasks/create",
      name: "taskCreate",
      component: () => import("@/views/TaskCreateView.vue"),
      meta: { requiresAuth: true },
    },
    {
      path: "/tasks/:id",
      name: "taskDetail",
      component: () => import("@/views/TaskDetailView.vue"),
      meta: { requiresAuth: true },
    },
    {
      path: "/tasks/:id/work",
      name: "taskWork",
      component: () => import("@/views/TaskWorkView.vue"),
      meta: { requiresAuth: true },
    },
    {
      path: "/profile",
      name: "profile",
      component: () => import("@/views/ProfileView.vue"),
      meta: { requiresAuth: true },
    },
    {
      path: "/admin",
      name: "admin",
      component: () => import("@/views/AdminView.vue"),
      meta: { requiresAuth: true, requiresAdmin: true },
    },
  ],
});

router.beforeEach(async (to, _, next) => {
  const auth = useAuthStore();

  if (!auth.isAuthenticated && to.meta.requiresAuth) {
    return next("/login");
  }

  if (auth.isAuthenticated && to.meta.guest) {
    return next("/");
  }

  if (to.meta.requiresAdmin && !auth.isAdmin) {
    return next("/");
  }

  next();
});

export default router;
