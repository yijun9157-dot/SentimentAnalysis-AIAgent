<script setup lang="ts">
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import 'echarts-wordcloud'
import gsap from 'gsap'
import { useI18n } from '../i18n'

const router = useRouter()
const { t } = useI18n()
const overview = ref<any>(null)
const articles = ref<any[]>([])
const keywordData = ref<any[]>([])
const loading = ref(true)
const chartInsts: any[] = []
let ctx: gsap.Context | null = null

// ── Agent Chat ──
const chatInput = ref('')
const chatMessages = ref<{role:string; text:string; steps?:any[]}[]>([])
const chatLoading = ref(false)

async function sendChat() {
  const q = chatInput.value.trim()
  if (!q || chatLoading.value) return
  chatInput.value = ''
  chatMessages.value.push({ role: 'user', text: q })
  chatLoading.value = true

  try {
    const resp = await fetch('/api/v1/agent/ask', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: q }),
    })
    const data = await resp.json()
    chatMessages.value.push({ role: 'agent', text: data.answer || '...', steps: data.details })
  } catch {
    chatMessages.value.push({ role: 'agent', text: '请求失败' })
  }
  chatLoading.value = false
  await nextTick()
  const el = document.querySelector('.chat-body')
  if (el) el.scrollTop = el.scrollHeight
}

// ── Data ──
async function loadData() {
  loading.value = true
  try {
    const [ov, art] = await Promise.all([
      fetch('/api/v1/dashboard/overview').then(r => r.json()),
      fetch('/api/v1/dashboard/articles?limit=15').then(r => r.json()),
    ])
    overview.value = ov; articles.value = art.articles || []
    try {
      const kw = await fetch('/api/v1/dashboard/keywords?hours=48').then(r => r.json())
      const words: any[] = []
      if (kw.domains) Object.values(kw.domains).forEach((arr: any) => words.push(...arr))
      keywordData.value = words.slice(0, 60)
    } catch {}
    if (!keywordData.value.length && overview.value?.sources) {
      keywordData.value = overview.value.sources.map((s: any) => ({ name: s.source, value: s.total * 3 }))
    }
  } catch {}
  loading.value = false
  await nextTick(); renderAllCharts(); animateIn()
}

function init(elId: string): any {
  const el = document.getElementById(elId) as HTMLDivElement
  if (!el) return null
  const c = echarts.init(el); chartInsts.push(c); return c
}

function renderAllCharts() {
  if (!overview.value) return
  chartInsts.forEach(c => c.dispose()); chartInsts.length = 0

  const pie = init('c-pie')
  if (pie) {
    const { positive, negative, neutral } = overview.value.sentiment
    pie.setOption({
      tooltip: { trigger: 'item' },
      series: [{ type: 'pie', radius: ['50%', '75%'], label: { show: false },
        data: [{ value: positive, name: 'Positive', itemStyle: { color: '#3b82f6' } },
               { value: negative, name: 'Negative', itemStyle: { color: '#f97316' } },
               { value: neutral, name: 'Neutral', itemStyle: { color: '#d4d4d8' } }] }],
    })
  }

  const srcBar = init('c-source')
  if (srcBar) {
    const srcs = overview.value.sources || []
    srcBar.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: 0, right: 0, top: 4, bottom: 0, containLabel: true },
      xAxis: { type: 'value', show: false },
      yAxis: { type: 'category', data: srcs.map((s: any) => s.source).reverse(), axisLabel: { color: '#999', fontSize: 10 }, axisLine: { show: false }, axisTick: { show: false } },
      series: [{ type: 'bar', data: srcs.map((s: any) => s.total).reverse(), barWidth: 10, itemStyle: { color: '#3b82f6', borderRadius: [0, 4, 4, 0] } }],
    })
  }

  const emo = init('c-emotion')
  if (emo) {
    const ec: Record<string, number> = {}
    articles.value.forEach((a: any) => { const e = a.sentiment === 'positive' ? 'joy' : a.sentiment === 'negative' ? 'anger' : 'neutral'; ec[e] = (ec[e] || 0) + 1 })
    const ed = Object.entries(ec).sort((a, b) => b[1] - a[1])
    emo.setOption({
      tooltip: { trigger: 'axis' }, grid: { left: 36, right: 8, top: 8, bottom: 20 },
      xAxis: { type: 'category', data: ed.map(e => e[0]), axisLabel: { color: '#999', fontSize: 9, rotate: 30 } },
      yAxis: { type: 'value', show: false },
      series: [{ type: 'bar', data: ed.map(e => e[1]), barWidth: 16,
        itemStyle: { color: (p: any) => ['#3b82f6','#f97316','#22c55e','#8b5cf6','#facc15','#ec4899'][p.dataIndex % 6], borderRadius: [4, 4, 0, 0] } }],
    })
  }

  const sp = init('c-sourcepie')
  if (sp) {
    const srcs = overview.value.sources || []
    sp.setOption({
      tooltip: { trigger: 'item' },
      series: [{ type: 'pie', radius: ['45%', '72%'], label: { show: false },
        data: srcs.map((s: any, i: number) => ({ value: s.total, name: s.source,
          itemStyle: { color: ['#3b82f6','#f97316','#22c55e','#8b5cf6','#facc15','#ec4899','#6366f1','#14b8a6','#f43f5e','#84cc16'][i % 10] } })) }],
    })
  }

  const wc = init('c-wordcloud')
  if (wc && keywordData.value.length) {
    wc.setOption({
      tooltip: { show: true },
      series: [{ type: 'wordCloud', shape: 'circle', sizeRange: [14, 42], rotationRange: [-30, 30], gridSize: 8,
        textStyle: { fontFamily: 'Inter,sans-serif', fontWeight: '500',
          color: () => ['#3b82f6','#f97316','#22c55e','#8b5cf6','#ec4899','#facc15'][Math.floor(Math.random() * 6)] },
        data: keywordData.value }],
    })
  }
}

function animateIn() {
  ctx = gsap.context(() => {
    gsap.from('.dash-card', { y: 16, opacity: 0, duration: .4, stagger: .06, ease: 'power2.out' })
    gsap.from('.chart-cell', { y: 16, opacity: 0, duration: .5, stagger: .06, ease: 'power2.out' })
    gsap.from('.feed-row', { y: 8, opacity: 0, duration: .25, stagger: .02, ease: 'power2.out' })
  })
}

onMounted(loadData)
onUnmounted(() => { ctx?.revert(); chartInsts.forEach(c => c.dispose()) })

function sent(s: string) { return s === 'positive' ? { t: 'POS', c: '#3b82f6' } : s === 'negative' ? { t: 'NEG', c: '#f97316' } : { t: 'NEU', c: '#999' } }
function srcAbbr(s: string) { const m: any = { weibo:'WB',douyin:'DY',bilibili:'BL',finance_sina:'FN',finance_cls:'FN',xueqiu:'XQ',wallstreetcn:'WS',jin10:'J10',concept_board:'CB',stock_gainer:'ST',github:'GH',xhs:'XH' }; return m[s] || s.slice(0,2).toUpperCase() }
</script>

<template>
  <div class="dash">
    <header class="dash-nav">
      <span class="nav-logo" @click="router.push('/')">Zhiyutong</span>
      <div class="nav-right">
        <button class="nav-link" @click="loadData">{{ t('dash.refresh') }}</button>
        <button class="nav-link" @click="router.push('/')">{{ t('dash.home') }}</button>
      </div>
    </header>

    <main v-if="!loading && overview" class="main">
      <section class="stats">
        <div class="dash-card card-total" v-for="c in [
          { l: t('dash.total'), v: overview.total },
          { l: 'Positive', v: overview.sentiment.positive },
          { l: 'Negative', v: overview.sentiment.negative },
          { l: 'Neutral', v: overview.sentiment.neutral },
        ]" :key="c.l"><span class="sv">{{ c.v }}</span><span class="sl">{{ c.l }}</span></div>
      </section>

      <section class="chart-row">
        <div class="chart-cell"><h4 class="ch-label">{{ t('dash.chart.sentiment') }}</h4><div id="c-pie" class="ch" /></div>
        <div class="chart-cell"><h4 class="ch-label">{{ t('dash.chart.sources') }}</h4><div id="c-source" class="ch" /></div>
      </section>

      <section class="chart-row">
        <div class="chart-cell"><h4 class="ch-label">{{ t('dash.chart.emotion') }}</h4><div id="c-emotion" class="ch" /></div>
        <div class="chart-cell"><h4 class="ch-label">{{ t('dash.chart.distribution') }}</h4><div id="c-sourcepie" class="ch" /></div>
      </section>

      <section class="chart-row chart-row-full" v-if="keywordData.length">
        <div class="chart-cell"><h4 class="ch-label">Word Cloud</h4><div id="c-wordcloud" class="ch ch-lg" /></div>
      </section>

      <!-- Agent Chat -->
      <section class="chat-section">
        <h4 class="ch-label">Agent</h4>
        <div class="chat-box">
          <div class="chat-body">
            <div v-if="!chatMessages.length" class="chat-hint">向 AI 提问舆情分析...</div>
            <div v-for="(m, i) in chatMessages" :key="i" :class="['chat-msg', m.role]">
              <div class="chat-role">{{ m.role === 'user' ? 'You' : 'Agent' }}</div>
              <div class="chat-text">{{ m.text }}</div>
              <div v-if="m.steps?.length" class="chat-steps">
                <span v-for="s in m.steps" :key="s.step" class="chat-step-tag">{{ s.tool }}</span>
              </div>
            </div>
            <div v-if="chatLoading" class="chat-msg agent"><div class="chat-text">分析中...</div></div>
          </div>
          <form class="chat-input" @submit.prevent="sendChat">
            <input v-model="chatInput" placeholder="提问：分析今天微博情绪 / 抖音有什么热点..." :disabled="chatLoading" />
            <button type="submit" :disabled="chatLoading || !chatInput.trim()">发送</button>
          </form>
        </div>
      </section>

      <section class="feed">
        <h3 class="feed-hd">{{ t('dash.feed') }}</h3>
        <div v-for="a in articles" :key="a.id" class="feed-row">
          <span class="fr-src">{{ srcAbbr(a.source) }}</span>
          <span class="fr-sent" :style="{color: sent(a.sentiment).c}">{{ sent(a.sentiment).t }}</span>
          <a class="fr-title" :href="a.url" target="_blank">{{ a.title }}</a>
          <span class="fr-time">{{ a.time?.slice(11,16) }}</span>
        </div>
      </section>
    </main>
    <div v-else class="load">Loading...</div>
  </div>
</template>

<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Inter',-apple-system,sans-serif;font-weight:400;background:#f9fafb;color:#1a1a1a;-webkit-font-smoothing:antialiased}
.dash{min-height:100dvh}
.dash-nav{display:flex;justify-content:space-between;align-items:center;padding:20px 48px;max-width:1200px;margin:0 auto;background:#fff;border-bottom:1px solid #f3f4f6}
.nav-logo{font-size:1.1rem;font-weight:600;cursor:pointer}
.nav-right{display:flex;gap:20px}
.nav-link{font-size:.82rem;color:#999;background:none;border:none;cursor:pointer;transition:color .3s}
.nav-link:hover{color:#1a1a1a}
.main{max-width:1100px;margin:0 auto;padding:28px 40px 80px}
.stats{display:flex;gap:14px;margin-bottom:24px}
.dash-card{flex:1;text-align:center;padding:24px 14px;border-radius:12px;background:#fff;box-shadow:0 1px 8px rgba(0,0,0,.04)}
.card-total:nth-child(1){border-top:3px solid #3b82f6}
.card-total:nth-child(2){border-top:3px solid #22c55e}
.card-total:nth-child(3){border-top:3px solid #f97316}
.card-total:nth-child(4){border-top:3px solid #8b5cf6}
.sv{display:block;font-size:2rem;font-weight:600;letter-spacing:-.02em}
.sl{display:block;font-size:.75rem;color:#999;margin-top:4px}
.chart-row{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px}
.chart-row-full{grid-template-columns:1fr}
.chart-cell{background:#fff;border-radius:12px;padding:16px 20px;box-shadow:0 1px 8px rgba(0,0,0,.04)}
.ch-label{font-size:.78rem;font-weight:500;color:#999;margin-bottom:4px}
.ch{height:220px;width:100%}
.ch-lg{height:320px}

/* Chat */
.chat-section{background:#fff;border-radius:12px;padding:16px 20px;box-shadow:0 1px 8px rgba(0,0,0,.04);margin-bottom:14px}
.chat-box{display:flex;flex-direction:column;gap:8px}
.chat-body{max-height:280px;overflow-y:auto;padding:4px 0}
.chat-hint{text-align:center;color:#ccc;font-size:.85rem;padding:20px}
.chat-msg{margin-bottom:12px}
.chat-msg.user .chat-text{background:#3b82f6;color:#fff;padding:8px 14px;border-radius:12px 12px 4px 12px;display:inline-block;max-width:80%;font-size:.88rem}
.chat-msg.agent .chat-text{background:#f3f4f6;color:#1a1a1a;padding:8px 14px;border-radius:12px 12px 12px 4px;display:inline-block;max-width:90%;font-size:.88rem;line-height:1.5}
.chat-role{font-size:.7rem;color:#999;margin-bottom:2px}
.chat-steps{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}
.chat-step-tag{font-size:.65rem;color:#3b82f6;background:#eff6ff;padding:2px 8px;border-radius:4px}
.chat-input{display:flex;gap:8px}
.chat-input input{flex:1;border:1px solid #e5e7eb;border-radius:8px;padding:10px 14px;font-size:.88rem;outline:none}
.chat-input input:focus{border-color:#3b82f6}
.chat-input button{background:#3b82f6;color:#fff;border:none;border-radius:8px;padding:10px 20px;font-size:.85rem;font-weight:500;cursor:pointer}
.chat-input button:disabled{opacity:.4;cursor:default}

.feed{background:#fff;border-radius:12px;padding:24px 28px;box-shadow:0 1px 8px rgba(0,0,0,.04)}
.feed-hd{font-size:.82rem;font-weight:500;color:#999;margin-bottom:14px;padding-bottom:10px;border-bottom:1px solid #f3f4f6}
.feed-row{display:flex;align-items:center;gap:12px;padding:9px 0;border-bottom:1px solid #fafafa}
.feed-row:last-child{border:0}
.fr-src{font-size:.65rem;font-weight:600;color:#d4d4d8;width:24px;flex-shrink:0}
.fr-sent{font-size:.65rem;font-weight:600;width:26px;flex-shrink:0}
.fr-title{flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:.84rem;color:#1a1a1a;transition:color .2s}
.fr-title:hover{color:#3b82f6}
.fr-time{font-size:.7rem;color:#d4d4d8;flex-shrink:0}
.load{display:flex;justify-content:center;align-items:center;height:60dvh;font-size:.95rem;color:#ccc}
@media(max-width:768px){.dash-nav,.main{padding-left:16px;padding-right:16px}.stats{flex-wrap:wrap;gap:8px}.dash-card{flex:1 1 45%}.chart-row{grid-template-columns:1fr}}
</style>
