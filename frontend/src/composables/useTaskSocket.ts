import { onMounted, onUnmounted, ref } from "vue";
import { useAuthStore } from "@/stores/auth";

export function useTaskSocket(taskId: string, onDeleted: () => void, onCommentAdded?: (segmentId: string) => void) {
  const auth = useAuthStore();
  let ws: WebSocket | null = null;
  const connected = ref(false);

  function connect() {
    const token = auth.accessToken;
    if (!token || !taskId) return;

    const protocol = location.protocol === "https:" ? "wss:" : "ws:";
    const url = `${protocol}//${location.host}/ws/v1/tasks/${taskId}?token=${encodeURIComponent(token)}`;

    ws = new WebSocket(url);
    ws.onopen = () => {
      connected.value = true;
    };
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "task_deleted") {
          onDeleted();
        } else if (data.type === "comment_added" && onCommentAdded) {
          onCommentAdded(data.segment_id);
        }
      } catch {
        // ignore malformed messages
      }
    };
    ws.onclose = () => {
      connected.value = false;
    };
  }

  function disconnect() {
    if (ws) {
      ws.onmessage = null;
      ws.onclose = null;
      ws.close();
      ws = null;
    }
    connected.value = false;
  }

  onMounted(() => {
    connect();
  });

  onUnmounted(() => {
    disconnect();
  });

  return { connected, disconnect };
}
