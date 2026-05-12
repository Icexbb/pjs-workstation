import client from "./client";
import type { Task, TaskCreate, TaskSegment, SegmentComment } from "@/types";

export const tasksApi = {
  list: (status?: string, includeDeleted = false) =>
    client
      .get<Task[]>("/tasks/", { params: { ...(status ? { status_filter: status } : {}), ...(includeDeleted ? { include_deleted: true } : {}) } })
      .then((r) => r.data),

  get: (id: string) => client.get<Task>(`/tasks/${id}`).then((r) => r.data),

  create: (data: TaskCreate) =>
    client.post<Task>("/tasks/", data).then((r) => r.data),

  update: (id: string, data: Partial<{ title: string; description: string }>) =>
    client.patch<Task>(`/tasks/${id}`, data).then((r) => r.data),

  delete: (id: string) => client.delete(`/tasks/${id}`),

  restore: (id: string) =>
    client.post<Task>(`/tasks/${id}/restore`).then((r) => r.data),

  permanentDelete: (id: string) => client.delete(`/tasks/${id}/permanent`),

  claimStage: (taskId: string, stageType: string) =>
    client.post<Task>(`/tasks/${taskId}/stages/${stageType}/claim`).then((r) => r.data),

  submitStage: (taskId: string, stageType: string) =>
    client.post<Task>(`/tasks/${taskId}/stages/${stageType}/submit`).then((r) => r.data),

  assignStage: (taskId: string, stageType: string, assignee_id: string) =>
    client.post<Task>(`/tasks/${taskId}/stages/${stageType}/assign`, { assignee_id }).then((r) => r.data),

  unclaimStage: (taskId: string, stageType: string) =>
    client.post<Task>(`/tasks/${taskId}/stages/${stageType}/unclaim`).then((r) => r.data),

  transferStage: (taskId: string, stageType: string, assignee_id: string) =>
    client.post<Task>(`/tasks/${taskId}/stages/${stageType}/transfer`, { assignee_id }).then((r) => r.data),

  // Segments
  getSegments: (taskId: string) =>
    client.get<TaskSegment[]>(`/tasks/${taskId}/segments`).then((r) => r.data),

  saveTranslation: (taskId: string, segmentId: string, translated_text: string, character_translated?: string) =>
    client.put<TaskSegment>(`/tasks/${taskId}/segments/${segmentId}/translate`, { translated_text, ...(character_translated !== undefined ? { character_translated } : {}) }).then((r) => r.data),

  saveProofread: (taskId: string, segmentId: string, proofread_text: string) =>
    client.put<TaskSegment>(`/tasks/${taskId}/segments/${segmentId}/proofread`, { proofread_text }).then((r) => r.data),

  saveConsensus: (taskId: string, segmentId: string, consensus_text: string) =>
    client.put<TaskSegment>(`/tasks/${taskId}/segments/${segmentId}/consensus`, { consensus_text }).then((r) => r.data),

  // Translation import/export (script type)
  exportTranslation: (taskId: string) =>
    client.get<{ text: string }>(`/tasks/${taskId}/translation/export`).then((r) => r.data),

  importTranslation: (taskId: string, text: string) =>
    client.post<{ imported: number }>(`/tasks/${taskId}/translation/import`, { text }).then((r) => r.data),

  // Segment comments
  getSegmentComments: (taskId: string, segmentId: string) =>
    client.get<SegmentComment[]>(`/tasks/${taskId}/segments/${segmentId}/comments`).then((r) => r.data),

  addSegmentComment: (taskId: string, segmentId: string, content: string) =>
    client.post<SegmentComment>(`/tasks/${taskId}/segments/${segmentId}/comments`, { content }).then((r) => r.data),

  deleteSegmentComment: (taskId: string, segmentId: string, commentId: string) =>
    client.delete(`/tasks/${taskId}/segments/${segmentId}/comments/${commentId}`),

  // Stage files
  uploadStageFile: (taskId: string, stageType: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return client.post(`/tasks/${taskId}/stages/${stageType}/upload`, form, {
      headers: { "Content-Type": "multipart/form-data" },
    }).then((r) => r.data);
  },

  downloadStageFile: (taskId: string, fileId: string) =>
    client.get(`/tasks/${taskId}/stages/files/download/${fileId}`, { responseType: "blob" }).then((r) => {
      const url = window.URL.createObjectURL(new Blob([r.data]));
      const a = document.createElement("a");
      a.href = url;
      const disposition = r.headers["content-disposition"];
      a.download = disposition?.match(/filename=(.+)/)?.[1]?.replace(/"/g, "") || "download";
      a.click();
      window.URL.revokeObjectURL(url);
    }),
};
