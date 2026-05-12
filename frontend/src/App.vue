<template>
  <NConfigProvider :locale="zhCN" :date-locale="dateZhCN">
    <NMessageProvider>
      <NDialogProvider>
        <AppHeader />
        <main class="max-w-[1400px] mx-auto px-4 py-5">
          <router-view />
        </main>
      </NDialogProvider>
    </NMessageProvider>
  </NConfigProvider>
</template>

<script setup lang="ts">
import { onMounted } from "vue";
import { zhCN, dateZhCN } from "naive-ui";
import AppHeader from "@/components/AppHeader.vue";
import { useAuthStore } from "@/stores/auth";

const auth = useAuthStore();
onMounted(async () => {
  if (auth.isAuthenticated) await auth.fetchUser();
});
</script>
