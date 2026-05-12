import client from "./client";
import type { User } from "@/types";

export const usersApi = {
  list: () => client.get<User[]>("/users/").then((r) => r.data),

  get: (id: string) => client.get<User>(`/users/${id}`).then((r) => r.data),

  updateProfile: (data: { nickname?: string }) =>
    client.patch<User>("/users/me/profile", data).then((r) => r.data),

  updateRoles: (userId: string, data: Record<string, boolean>) =>
    client.patch<User>(`/users/${userId}/roles`, data).then((r) => r.data),
};
