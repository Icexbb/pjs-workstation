export interface User {
  id: string;
  username: string;
  nickname: string | null;
  email: string;
  is_admin: boolean;
  is_translator: boolean;
  is_proofreader: boolean;
  is_timeliner: boolean;
  is_timeline_proofreader: boolean;
  is_publisher: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface StageFile {
  id: string;
  stage_id: string;
  filename: string;
  file_path: string;
  uploaded_by: string;
  created_at: string;
}

export interface TaskStage {
  id: string;
  stage_type: "translation" | "proofreading" | "consensus" | "timing" | "timing_proofreading" | "publishing";
  status: "pending" | "in_progress" | "completed" | "skipped";
  assignee_id: string | null;
  assignee: User | null;
  files: StageFile[];
  sort_order: number;
  created_at: string;
  updated_at: string;
}

export interface SegmentComment {
  id: string;
  segment_id: string;
  user_id: string;
  user: User | null;
  content: string;
  created_at: string;
}

export interface TaskSegment {
  id: string;
  task_id: string;
  segment_index: number;
  event_type: "dialog" | "banner" | "marker" | null;
  character_original: string | null;
  character_translated: string | null;
  close_window: boolean;
  source_text: string;
  translated_text: string | null;
  proofread_text: string | null;
  consensus_text: string | null;
  created_at: string;
  comments: SegmentComment[];
}

export interface Task {
  id: string;
  title: string;
  description: string | null;
  task_type: "generic" | "script";
  creator_id: string;
  creator: User | null;
  status: "pending" | "translating" | "proofreading" | "consensus" | "timing" | "timing_proofreading" | "publishing" | "completed";
  enable_proofreading: boolean;
  enable_consensus: boolean;
  enable_timing: boolean;
  enable_timing_proofreading: boolean;
  enable_publishing: boolean;
  is_deleted: boolean;
  deleted_at: string | null;
  stages: TaskStage[];
  segments: TaskSegment[];
  created_at: string;
  updated_at: string;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface RegisterRequest {
  username: string;
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface TaskCreate {
  title: string;
  description?: string;
  task_type?: "generic" | "script";
  segments_text?: string;
  script_json?: string;
  enable_proofreading: boolean;
  enable_consensus: boolean;
  enable_timing: boolean;
  enable_timing_proofreading: boolean;
  enable_publishing: boolean;
  translator_id?: string;
  proofreader_id?: string;
  timeliner_id?: string;
  timeline_proofreader_id?: string;
}

export const STAGE_LABELS: Record<string, string> = {
  translation: "翻译",
  proofreading: "校对",
  consensus: "合意",
  timing: "时轴",
  timing_proofreading: "轴校",
  publishing: "发布",
};

export const STATUS_LABELS: Record<string, string> = {
  pending: "待开始",
  translating: "翻译中",
  proofreading: "校对中",
  consensus: "合意中",
  timing: "时轴中",
  timing_proofreading: "轴校中",
  completed: "已完成",
};

export const STAGE_STATUS_LABELS: Record<string, string> = {
  pending: "待开始",
  in_progress: "进行中",
  completed: "已完成",
  skipped: "已跳过",
};
