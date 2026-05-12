<template>
  <div class="flex justify-center pt-16">
    <NCard title="登录" class="w-[380px]" :bordered="false" style="border-radius:12px">
      <NForm ref="formRef" :rules="rules" :model="form">
        <NFormItem label="用户名" path="username">
          <NInput v-model:value="form.username" placeholder="请输入用户名">
            <template #prefix><NIcon size="16"><PersonOutline /></NIcon></template>
          </NInput>
        </NFormItem>
        <NFormItem label="密码" path="password">
          <NInput v-model:value="form.password" type="password" placeholder="请输入密码" @keyup.enter="handleLogin">
            <template #prefix><NIcon size="16"><LockClosedOutline /></NIcon></template>
          </NInput>
        </NFormItem>
      </NForm>
      <NButton type="primary" block :loading="loading" @click="handleLogin">
        <template #icon><NIcon size="18"><LogInOutline /></NIcon></template>
        {{ loading ? "登录中..." : "登录" }}
      </NButton>
      <div class="mt-4 text-center text-sm text-gray-400">
        没有账号？<router-link to="/register">去注册</router-link>
      </div>
    </NCard>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { PersonOutline, LockClosedOutline, LogInOutline } from "@vicons/ionicons5";

const router = useRouter();
const auth = useAuthStore();
const message = useMessage();
const formRef = ref();
const loading = ref(false);
const form = ref({ username: "", password: "" });
const rules = {
  username: [{ required: true, message: "请输入用户名", trigger: "blur" }],
  password: [{ required: true, message: "请输入密码", trigger: "blur" }],
};

async function handleLogin() {
  try {
    await formRef.value?.validate();
  } catch { return; }
  loading.value = true;
  try {
    await auth.login(form.value);
    router.push("/");
  } catch (e: any) {
    message.error(e.response?.data?.detail || "登录失败");
  } finally {
    loading.value = false;
  }
}
</script>
