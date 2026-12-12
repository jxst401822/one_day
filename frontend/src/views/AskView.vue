<script setup lang="ts">
import { nextTick, ref } from 'vue'
import { askQuestion } from '@/api/ask'
import { ApiError } from '@/api/client'
import type { AskSource } from '@/types'

interface ChatMessage {
  id: number
  role: 'user' | 'assistant'
  kind: 'text' | 'answer' | 'llm_unavailable' | 'error'
  content: string
  sources?: AskSource[]
  pending?: boolean
}

const messages = ref<ChatMessage[]>([])
const draft = ref('')
const pending = ref(false)
const scrollBox = ref<HTMLElement | null>(null)
let seq = 0

const suggestions = [
  '北京烤鸭是怎么来的？',
  '川菜为什么以麻辣著称？',
  '冬阴功汤里都有什么食材？',
  '粤菜的代表菜有哪些？'
]

interface Segment {
  type: 'text' | 'link'
  text: string
  to?: string
}

/** 把回答中的 [dish:id] / [cuisine:id] 渲染为可点击路由链接 */
function segmentsOf(msg: ChatMessage): Segment[] {
  const out: Segment[] = []
  const re = /\[(dish|cuisine):([^\]\s]+)\]/g
  let last = 0
  let m: RegExpExecArray | null
  while ((m = re.exec(msg.content)) !== null) {
    if (m.index > last) out.push({ type: 'text', text: msg.content.slice(last, m.index) })
    const kind = m[1] as 'dish' | 'cuisine'
    const id = m[2]
    const src = msg.sources?.find((s) => s.type === kind && s.id === id)
    out.push({
      type: 'link',
      text: src?.title ?? (kind === 'dish' ? `菜品 ${id}` : `菜系 ${id}`),
      to: kind === 'dish' ? `/dishes/${id}` : `/cuisines/${id}`
    })
    last = m.index + m[0].length
  }
  if (last < msg.content.length) out.push({ type: 'text', text: msg.content.slice(last) })
  return out
}

function sourceLink(s: AskSource): string {
  return s.type === 'dish' ? `/dishes/${s.id}` : `/cuisines/${s.id}`
}

async function scrollBottom() {
  await nextTick()
  const el = scrollBox.value
  if (el) el.scrollTop = el.scrollHeight
}

async function send(text?: string) {
  const question = (text ?? draft.value).trim()
  if (!question || pending.value) return
  draft.value = ''
  messages.value.push({ id: ++seq, role: 'user', kind: 'text', content: question })
  const placeholder: ChatMessage = {
    id: ++seq,
    role: 'assistant',
    kind: 'answer',
    content: '',
    pending: true
  }
  messages.value.push(placeholder)
  pending.value = true
  scrollBottom()
  try {
    const res = await askQuestion(question)
    placeholder.content = res.answer
    placeholder.sources = res.sources ?? []
    placeholder.pending = false
  } catch (e) {
    placeholder.pending = false
    if (e instanceof ApiError && e.code === 'llm_unavailable') {
      placeholder.kind = 'llm_unavailable'
      placeholder.content = '问答功能需要配置百炼 API Key'
    } else {
      placeholder.kind = 'error'
      placeholder.content = (e as Error).message ?? '问答请求失败'
    }
  } finally {
    pending.value = false
    scrollBottom()
  }
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault()
    send()
  }
}
</script>

<template>
  <div class="page ask-page">
    <header class="page-head rise">
      <div>
        <p class="kicker">ASK THE LIBRARY · RAG</p>
        <h1>美食问答</h1>
        <p class="sub">只根据库内资料回答：由来、食材、做法……每个结论都带来源，点进去就能看。</p>
      </div>
      <span class="head-stamp stamp" aria-hidden="true">问</span>
    </header>

    <div class="chat paper-card rise" style="animation-delay: 0.08s">
      <div ref="scrollBox" class="chat-scroll">
        <!-- 欢迎 / 建议 -->
        <div v-if="messages.length === 0" class="welcome">
          <span class="stamp welcome-seal">问</span>
          <h3 class="serif">想知道哪道菜的来历？</h3>
          <p>我会检索菜系与菜品资料，再请大模型组织答案，并附上可点击的来源。</p>
          <div class="suggestions">
            <button v-for="s in suggestions" :key="s" class="sug" @click="send(s)">{{ s }}</button>
          </div>
        </div>

        <!-- 消息 -->
        <div v-for="msg in messages" :key="msg.id" class="msg" :class="msg.role">
          <template v-if="msg.role === 'user'">
            <div class="bubble user-bubble">{{ msg.content }}</div>
          </template>
          <template v-else>
            <span class="avatar stamp">答</span>
            <div class="assistant-body">
              <!-- 思考中 -->
              <div v-if="msg.pending" class="bubble thinking">
                <span class="dot" /><span class="dot" /><span class="dot" />
                <i>正在检索资料库…</i>
              </div>
              <!-- LLM 未配置 -->
              <div v-else-if="msg.kind === 'llm_unavailable'" class="notice-card">
                <b class="serif">问答功能需要配置百炼 API Key</b>
                <p>
                  后端尚未配置 DASHSCOPE_API_KEY（见 .env.example）。
                  配置后重启 FastAPI，即可基于库内资料回答由来等问题。
                  搜索、冰箱、护照等功能不受影响。
                </p>
              </div>
              <!-- 错误 -->
              <div v-else-if="msg.kind === 'error'" class="notice-card error">
                <b class="serif">这次没有答上来</b>
                <p>{{ msg.content }}</p>
              </div>
              <!-- 正常回答 -->
              <div v-else class="bubble answer-bubble">
                <p class="answer-text">
                  <template v-for="(seg, i) in segmentsOf(msg)" :key="i">
                    <router-link v-if="seg.type === 'link'" :to="seg.to!" class="src-link">
                      {{ seg.text }}
                    </router-link>
                    <span v-else>{{ seg.text }}</span>
                  </template>
                </p>
                <div v-if="msg.sources?.length" class="sources">
                  <span class="sources-label">来源</span>
                  <router-link
                    v-for="s in msg.sources"
                    :key="`${s.type}-${s.id}`"
                    :to="sourceLink(s)"
                    class="source-chip"
                    :class="s.type"
                  >
                    <i>{{ s.type === 'dish' ? '菜' : '系' }}</i>
                    {{ s.title }}
                  </router-link>
                </div>
              </div>
            </div>
          </template>
        </div>
      </div>

      <!-- 输入区 -->
      <div class="composer">
        <textarea
          v-model="draft"
          rows="2"
          placeholder="问点什么…（Enter 发送，Shift+Enter 换行）"
          :disabled="pending"
          @keydown="onKeydown"
        />
        <el-button type="primary" class="send-btn" :loading="pending" :disabled="!draft.trim()" @click="send()">
          提 问
        </el-button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.ask-page {
  max-width: 1020px;
}
.page-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 24px;
}
.kicker {
  margin: 0 0 8px;
  font-size: 11px;
  letter-spacing: 0.36em;
  color: var(--indigo);
  font-weight: 700;
}
.page-head h1 {
  margin: 0;
  font-size: 36px;
  font-weight: 900;
}
.sub {
  margin: 10px 0 0;
  font-size: 13.5px;
  color: var(--ink-soft);
  line-height: 1.8;
}
.head-stamp {
  width: 84px;
  height: 84px;
  font-size: 36px;
  color: var(--indigo);
  transform: rotate(8deg);
  opacity: 0.8;
  flex: none;
  margin-top: 8px;
}

/* ---- 聊天区 ---- */
.chat {
  margin-top: 24px;
  display: flex;
  flex-direction: column;
  height: calc(100vh - var(--nav-h) - 250px);
  min-height: 460px;
  overflow: hidden;
}
.chat-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 26px 28px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.welcome {
  margin: auto;
  text-align: center;
  max-width: 520px;
  padding: 20px 0;
}
.welcome-seal {
  width: 76px;
  height: 76px;
  font-size: 32px;
  color: var(--indigo);
  margin: 0 auto 16px;
  display: flex;
  transform: rotate(-8deg);
}
.welcome h3 {
  margin: 0 0 8px;
  font-size: 21px;
}
.welcome p {
  margin: 0 0 20px;
  font-size: 13px;
  line-height: 1.8;
  color: var(--ink-soft);
}
.suggestions {
  display: flex;
  flex-wrap: wrap;
  gap: 9px;
  justify-content: center;
}
.sug {
  border: 1.5px dashed var(--line-strong);
  background: var(--paper-overlay);
  color: var(--ink-soft);
  font-size: 12.5px;
  padding: 6px 15px;
  border-radius: 999px;
  cursor: pointer;
  transition: all 0.2s;
  font-family: var(--font-body);
}
.sug:hover {
  border-color: var(--indigo);
  border-style: solid;
  color: var(--indigo);
  background: var(--indigo-soft);
  transform: translateY(-2px);
}

/* ---- 消息 ---- */
.msg {
  display: flex;
  gap: 12px;
  animation: rise-in 0.4s cubic-bezier(0.22, 1, 0.36, 1) both;
}
.msg.user {
  justify-content: flex-end;
}
.bubble {
  max-width: 76%;
  padding: 12px 16px;
  border-radius: 12px;
  font-size: 14px;
  line-height: 1.85;
}
.user-bubble {
  background: linear-gradient(135deg, var(--chili), var(--chili-deep));
  color: #fdf3e3;
  border-bottom-right-radius: 3px;
  box-shadow: 0 4px 14px rgba(158, 47, 20, 0.3);
  white-space: pre-wrap;
}
.avatar {
  width: 38px;
  height: 38px;
  font-size: 16px;
  flex: none;
  color: var(--indigo);
  background: var(--paper-card);
  transform: rotate(-7deg);
  margin-top: 2px;
}
.assistant-body {
  min-width: 0;
  max-width: 82%;
}
.answer-bubble {
  background: var(--paper-overlay);
  border: 1px solid var(--line);
  border-bottom-left-radius: 3px;
  max-width: 100%;
}
.answer-text {
  margin: 0;
  white-space: pre-wrap;
  color: var(--ink);
}
.src-link {
  display: inline;
  color: var(--chili);
  font-weight: 700;
  border-bottom: 1.5px dashed rgba(199, 62, 29, 0.55);
  padding: 0 1px;
}
.src-link:hover {
  background: var(--chili-soft);
  border-bottom-style: solid;
}
.sources {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px dashed var(--line-strong);
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 7px;
}
.sources-label {
  font-size: 11px;
  letter-spacing: 0.2em;
  color: var(--ink-faint);
}
.source-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  padding: 3px 11px 3px 5px;
  border-radius: 999px;
  border: 1px solid;
  transition: transform 0.15s;
}
.source-chip:hover {
  transform: translateY(-1px);
}
.source-chip i {
  font-style: normal;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 10px;
  font-family: var(--font-serif);
  color: #fdf6e8;
}
.source-chip.dish {
  color: var(--chili);
  border-color: rgba(199, 62, 29, 0.4);
  background: var(--chili-soft);
}
.source-chip.dish i { background: var(--chili); }
.source-chip.cuisine {
  color: var(--indigo);
  border-color: rgba(58, 91, 160, 0.4);
  background: var(--indigo-soft);
}
.source-chip.cuisine i { background: var(--indigo); }

/* 思考中 */
.thinking {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  background: var(--paper-overlay);
  border: 1px solid var(--line);
  color: var(--ink-faint);
  font-size: 12.5px;
}
.thinking i {
  font-style: normal;
  margin-left: 6px;
}
.thinking .dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--saffron);
  animation: blink 1.2s infinite;
}
.thinking .dot:nth-child(2) { animation-delay: 0.2s; }
.thinking .dot:nth-child(3) { animation-delay: 0.4s; }
@keyframes blink {
  0%, 80%, 100% { opacity: 0.25; transform: scale(0.8); }
  40% { opacity: 1; transform: scale(1); }
}

/* 提示卡 */
.notice-card {
  background: var(--ai-soft);
  border: 1px dashed rgba(124, 77, 188, 0.5);
  border-radius: 12px;
  padding: 16px 20px;
  max-width: 560px;
}
.notice-card b {
  display: block;
  font-size: 15px;
  color: var(--purple);
  margin-bottom: 6px;
}
.notice-card p {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.8;
  color: var(--ink-soft);
}
.notice-card.error {
  background: #f8eae8;
  border-color: rgba(166, 27, 27, 0.4);
}
.notice-card.error b {
  color: var(--danger);
}

/* ---- 输入区 ---- */
.composer {
  display: flex;
  gap: 12px;
  align-items: flex-end;
  padding: 16px 20px;
  border-top: 2px dashed var(--line-strong);
  background: var(--paper-overlay);
}
.composer textarea {
  flex: 1;
  resize: none;
  border: 1.5px solid var(--line-strong);
  border-radius: 10px;
  background: var(--paper-card);
  padding: 10px 14px;
  font-size: 14px;
  line-height: 1.6;
  color: var(--ink);
  outline: none;
  font-family: var(--font-body);
  transition: border-color 0.2s, box-shadow 0.2s;
}
.composer textarea:focus {
  border-color: var(--chili);
  box-shadow: 0 0 0 3px rgba(199, 62, 29, 0.14);
}
.send-btn {
  height: auto;
  padding: 12px 26px;
  font-size: 14px;
  letter-spacing: 0.2em;
}
</style>