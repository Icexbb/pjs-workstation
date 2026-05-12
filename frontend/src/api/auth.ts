import client from "./client";
import type { LoginRequest, RegisterRequest, TokenResponse, User } from "@/types";

export const authApi = {
  login: (data: LoginRequest) =>
    client.post<TokenResponse>("/auth/login", data).then((r) => r.data),

  register: (data: RegisterRequest) =>
    client.post<User>("/auth/register", data).then((r) => r.data),

  refresh: (refresh_token: string) =>
    client
      .post<TokenResponse>("/auth/refresh", { refresh_token })
      .then((r) => r.data),

  getMe: () => client.get<User>("/auth/me").then((r) => r.data),
};
