<template>
  <div class="flex justify-center pt-16">
    <NCard title="注册" class="w-[380px]" :bordered="false" style="border-radius:12px">
      <NForm ref="formRef" :rules="rules" :model="form">
        <NFormItem label="用户名" path="username">
          <NInput v-model:value="form.username" placeholder="请输入用户名">
            <template #prefix><NIcon size="16"><PersonOutline /></NIcon></template>
          </NInput>
        </NFormItem>
        <NFormItem label="邮箱" path="email">
          <NInput v-model:value="form.email" placeholder="请输入邮箱">
            <template #prefix><NIcon size="16"><MailOutline /></NIcon></template>
          </NInput>
        </NFormItem>
        <NFormItem label="密码" path="password">
          <NInput v-model:value="form.password" type="password" placeholder="至少6位密码">
            <template #prefix><NIcon size="16"><LockClosedOutline /></NIcon></template>
          </NInput>
        </NFormItem>
      </NForm>
      <NButton type="primary" block :loading="loading" @click="handleRegister">
        <template #icon><NIcon size="18"><PersonAddOutline /></NIcon></template>
        {{ loading ? "注册中..." : "注册" }}
      </NButton>
      <div class="mt-4 text-center text-sm text-gray-400">
        已有账号？<router-link to="/login">去登录</router-link>
      </div>
    </NCard>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { PersonOutline, MailOutline, LockClosedOutline, PersonAddOutline } from "@vicons/ionicons5";

const router = useRouter();
const auth = useAuthStore();
const message = useMessage();
const formRef = ref();
const loading = ref(false);
const form = ref({ username: "", email: "", password: "" });
const rules = {
  username: [{ required: true, message: "请输入用户名", trigger: "blur" }],
  email: [
    { required: true, message: "请输入邮箱", trigger: "blur" },
    { type: "email" as const, message: "邮箱格式不正确", trigger: "blur" },
  ],
  password: [
    { required: true, message: "请输入密码", trigger: "blur" },
    { min: 6, message: "密码至少6位", trigger: "blur" },
  ],
};

async function handleRegister() {
  try {
    await formRef.value?.validate();
  } catch { return; }
  loading.value = true;
  try {
    await auth.register(form.value);
    message.success("注册成功，即将跳转登录...");
    setTimeout(() => router.push("/login"), 1200);
  } catch (e: any) {
    message.error(e.response?.data?.detail || "注册失败");
  } finally {
    loading.value = false;
  }
}
</script>
