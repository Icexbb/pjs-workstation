import { defineStore } from "pinia";
import { ref, computed } from "vue";
import { authApi } from "@/api/auth";
import type { User, LoginRequest, RegisterRequest } from "@/types";

export const useAuthStore = defineStore("auth", () => {
  const user = ref<User | null>(null);
  const accessToken = ref<string | null>(localStorage.getItem("access_token"));
  const refreshToken = ref<string | null>(localStorage.getItem("refresh_token"));

  const isAuthenticated = computed(() => !!accessToken.value);
  const isAdmin = computed(() => user.value?.is_admin ?? false);
  const isTranslator = computed(() => user.value?.is_translator ?? false);
  const isProofreader = computed(() => user.value?.is_proofreader ?? false);
  const isTimeliner = computed(() => user.value?.is_timeliner ?? false);
  const isTimelineProofreader = computed(() => user.value?.is_timeline_proofreader ?? false);
  const isPublisher = computed(() => user.value?.is_publisher ?? false);

  async function login(data: LoginRequest) {
    const res = await authApi.login(data);
    accessToken.value = res.access_token;
    refreshToken.value = res.refresh_token;
    localStorage.setItem("access_token", res.access_token);
    localStorage.setItem("refresh_token", res.refresh_token);
    await fetchUser();
  }

  async function register(data: RegisterRequest) {
    await authApi.register(data);
  }

  async function fetchUser() {
    if (!accessToken.value) return;
    try {
      user.value = await authApi.getMe();
    } catch {
      logout();
    }
  }

  function logout() {
    user.value = null;
    accessToken.value = null;
    refreshToken.value = null;
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
  }

  return {
    user,
    accessToken,
    refreshToken,
    isAuthenticated,
    isAdmin,
    isTranslator,
    isProofreader,
    isTimeliner,
    isTimelineProofreader,
    isPublisher,
    login,
    register,
    fetchUser,
    logout,
  };
});
