<template>
  <header class="bg-white shadow-sm sticky top-0 z-50">
    <div class="max-w-[1400px] mx-auto px-4 h-[52px] flex items-center justify-between">
      <div class="flex items-center gap-8">
        <router-link to="/" class="text-lg font-bold !text-blue-500 hover:!no-underline flex items-center gap-1.5">
          <NIcon size="22" color="#3b82f6"><GridOutline /></NIcon> 字幕组协作平台
        </router-link>
        <nav class="flex gap-5">
          <router-link to="/tasks" class="text-sm text-gray-500 hover:text-blue-500 flex items-center gap-1"><NIcon size="16"><DocumentTextOutline /></NIcon>任务列表</router-link>
          <router-link v-if="auth.isAuthenticated" to="/tasks/create" class="text-sm text-gray-500 hover:text-blue-500 flex items-center gap-1"><NIcon size="16"><AddCircleOutline /></NIcon>创建任务</router-link>
          <router-link v-if="auth.isAdmin" to="/admin" class="text-sm text-gray-500 hover:text-blue-500 flex items-center gap-1"><NIcon size="16"><SettingsOutline /></NIcon>管理后台</router-link>
        </nav>
      </div>
      <div class="flex items-center gap-3">
        <template v-if="auth.isAuthenticated">
          <router-link to="/profile" class="text-sm text-gray-700 hover:text-blue-500 flex items-center gap-1">
            <NIcon size="16"><PersonOutline /></NIcon>
            {{ auth.user?.nickname || auth.user?.username }}
          </router-link>
          <NTag v-if="auth.isAdmin" size="small" type="error" :bordered="false">管理员</NTag>
          <NTag v-if="auth.isTranslator" size="small" type="info" :bordered="false">翻译</NTag>
          <NTag v-if="auth.isProofreader" size="small" type="success" :bordered="false">校对</NTag>
          <NButton size="small" @click="logout">
            <template #icon><NIcon size="16"><LogOutOutline /></NIcon></template>退出
          </NButton>
        </template>
        <template v-else>
          <NButton size="small" type="primary" tag="a" :href="router.resolve('/login').href">
            <template #icon><NIcon size="16"><LogInOutline /></NIcon></template>登录
          </NButton>
        </template>
      </div>
    </div>
  </header>
</template>

<script setup lang="ts">
import { useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { GridOutline, DocumentTextOutline, AddCircleOutline, SettingsOutline, PersonOutline, LogOutOutline, LogInOutline } from "@vicons/ionicons5";

const router = useRouter();
const auth = useAuthStore();

function logout() {
  auth.logout();
  router.push("/login");
}
</script>
