<script setup lang="ts">
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { useI18n } from '../i18n'

gsap.registerPlugin(ScrollTrigger)

const router = useRouter()
const { t, lang, toggleLang } = useI18n()
const stats = ref({ total: 0, positive: 0, negative: 0, neutral: 0 })
const ctx = ref<gsap.Context>()

async function loadStats() {
  try { const r = await fetch('/api/v1/dashboard/overview'); const d = await r.json(); stats.value = { total: d.total, ...d.sentiment } } catch { /* */ }
}

function animateAll() {
  ctx.value = gsap.context(() => {
    const tl = gsap.timeline({ defaults: { ease: 'power4.out' } })
    tl.from('.nav', { y: -40, opacity: 0, duration: .6 })
    tl.from('.hero-badge', { y: 30, opacity: 0, duration: .5 }, '-=.3')
    tl.from('.hero-line', { y: 50, opacity: 0, duration: .7, stagger: .12 }, '-=.2')
    tl.from('.hero-btn', { y: 20, opacity: 0, duration: .4, stagger: .1 }, '-=.3')
    gsap.from('.stat-card', { scrollTrigger: { trigger: '.stats-band', start: 'top 80%' }, y: 60, opacity: 0, duration: .6, stagger: .1, ease: 'power3.out' })
    gsap.from('.feature-item', { scrollTrigger: { trigger: '.features-band', start: 'top 78%' }, y: 40, opacity: 0, duration: .5, stagger: .08, ease: 'power3.out' })
    gsap.from('.cta-block', { scrollTrigger: { trigger: '.cta-band', start: 'top 85%' }, scale: .95, opacity: 0, duration: .6, ease: 'back.out(1.5)' })
  })
}

onMounted(async () => { await loadStats(); await nextTick(); animateAll() })
onUnmounted(() => ctx.value?.revert())
</script>

<template>
  <div class="page"><div class="noise" />
    <nav class="nav">
      <span class="logo" @click="router.push('/')">ZHIYUTONG<span class="logo-dot">.</span></span>
      <div class="nav-actions">
        <button class="lang-toggle" @click="toggleLang">{{ t('lang.label') }}</button>
        <button class="btn-outline" @click="router.push('/login')">{{ t('nav.signin') }}</button>
        <button class="btn-solid" @click="router.push('/dashboard')">{{ t('nav.dashboard') }}</button>
      </div>
    </nav>
    <section class="hero-band">
      <div class="hero-badge">{{ t('hero.badge') }}</div>
      <h1 class="hero-title"><span class="hero-line">{{ t('hero.line1') }}</span><span class="hero-line">{{ t('hero.line2') }}</span><span class="hero-line accent">{{ t('hero.line3') }}</span></h1>
      <p class="hero-desc">{{ t('hero.desc') }}</p>
      <div class="hero-actions">
        <button class="hero-btn btn-solid btn-lg" @click="router.push('/dashboard')">{{ t('hero.cta1') }}<svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M2 8h12M10 4l4 4-4 4" stroke="currentColor" stroke-width="2.5" stroke-linecap="square"/></svg></button>
        <button class="hero-btn btn-outline btn-lg" @click="router.push('/login')">{{ t('hero.cta2') }}</button>
      </div>
    </section>
    <section class="stats-band"><div class="stats-grid">
      <div v-for="s in [{ l: t('stats.total'), v: stats.total, c: '#000' },{ l: t('stats.positive'), v: stats.positive, c: '#000' },{ l: t('stats.negative'), v: stats.negative, c: '#FF6B00' },{ l: t('stats.neutral'), v: stats.neutral, c: '#000' }]" :key="s.l" class="stat-card" :style="{'--accent': s.c}"><span class="stat-num">{{ s.v }}</span><span class="stat-label">{{ s.l }}</span></div>
    </div></section>
    <div class="divider" />
    <section class="features-band"><h2 class="section-title">{{ t('features.title') }}</h2><div class="features-list">
      <div class="feature-item"><span class="fi-num">01</span><div class="fi-body"><h3>{{ t('feat.1.title') }}</h3><p>{{ t('feat.1.desc') }}</p></div></div>
      <div class="feature-item"><span class="fi-num">02</span><div class="fi-body"><h3>{{ t('feat.2.title') }}</h3><p>{{ t('feat.2.desc') }}</p></div></div>
      <div class="feature-item"><span class="fi-num">03</span><div class="fi-body"><h3>{{ t('feat.3.title') }}</h3><p>{{ t('feat.3.desc') }}</p></div></div>
      <div class="feature-item"><span class="fi-num">04</span><div class="fi-body"><h3>{{ t('feat.4.title') }}</h3><p>{{ t('feat.4.desc') }}</p></div></div>
    </div></section>
    <section class="cta-band"><div class="cta-block"><h2>{{ t('cta.title') }}</h2><p>{{ t('cta.sub') }}</p><button class="btn-solid btn-lg" @click="router.push('/login')">{{ t('cta.btn') }}<svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M2 8h12M10 4l4 4-4 4" stroke="currentColor" stroke-width="2.5" stroke-linecap="square"/></svg></button></div></section>
    <footer class="footer"><span>ZHIYUTONG</span><span class="footer-div">|</span><span>{{ t('footer.system') }}</span><span class="footer-div">|</span><span>2026</span></footer>
  </div>
</template>

<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=IBM+Plex+Sans:wght@400;500;600&display=swap');
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
body{font-family:'IBM Plex Sans',-apple-system,sans-serif;background:#FFFDF0;color:#000;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
.page{position:relative;min-height:100dvh}
.noise{position:fixed;inset:0;z-index:100;pointer-events:none;opacity:.03;background-image:url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.75' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")}
.nav{display:flex;justify-content:space-between;align-items:center;padding:1.5rem 2rem;border-bottom:3px solid #000;background:#FFFDF0;position:sticky;top:0;z-index:50}
.logo{font-family:'Space Grotesk',sans-serif;font-weight:900;font-size:1.3rem;letter-spacing:-.03em;cursor:pointer}
.logo-dot{color:#FF6B00}
.nav-actions{display:flex;gap:.75rem;align-items:center}
.lang-toggle{font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:.8rem;background:#000;color:#FF6B00;border:3px solid #000;padding:8px 14px;cursor:pointer;transition:transform .12s,box-shadow .12s}
.lang-toggle:hover{transform:translate(-2px,-2px);box-shadow:4px 4px 0 #000}
.btn-solid{font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:.85rem;background:#FF6B00;color:#000;border:3px solid #000;padding:10px 22px;cursor:pointer;box-shadow:4px 4px 0 #000;transition:transform .12s,box-shadow .12s}
.btn-solid:hover{transform:translate(-2px,-2px);box-shadow:6px 6px 0 #000}
.btn-solid:active{transform:translate(2px,2px);box-shadow:2px 2px 0 #000}
.btn-outline{font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:.85rem;background:#FFFDF0;color:#000;border:3px solid #000;padding:10px 22px;cursor:pointer;box-shadow:4px 4px 0 #000;transition:transform .12s,box-shadow .12s}
.btn-outline:hover{transform:translate(-2px,-2px);box-shadow:6px 6px 0 #000}
.btn-outline:active{transform:translate(2px,2px);box-shadow:2px 2px 0 #000}
.btn-lg{padding:14px 30px;font-size:.95rem;display:inline-flex;align-items:center;gap:.6rem}
.hero-band{padding:8rem 2rem 6rem;max-width:1000px;margin:0 auto}
.hero-badge{font-family:'IBM Plex Sans',sans-serif;font-weight:600;font-size:.8rem;display:inline-block;border:3px solid #000;padding:6px 16px;margin-bottom:2.5rem;background:#FF6B00;color:#000}
.hero-title{font-family:'Space Grotesk',sans-serif;font-weight:900;font-size:4.5rem;line-height:1.05;letter-spacing:-.03em;margin-bottom:2rem}
.hero-line{display:block}
.hero-line.accent{color:#FF6B00}
.hero-desc{font-family:'IBM Plex Sans',sans-serif;font-size:1.15rem;line-height:1.6;max-width:520px;margin-bottom:2.5rem;color:#333}
.hero-actions{display:flex;gap:1rem;flex-wrap:wrap}
.stats-band{padding:4rem 2rem;max-width:1000px;margin:0 auto}
.stats-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:1.5rem}
.stat-card{border:3px solid #000;padding:2rem 1.5rem;box-shadow:6px 6px 0 #000;background:#FFFDF0;transition:transform .15s,box-shadow .15s}
.stat-card:hover{transform:translate(-2px,-2px);box-shadow:8px 8px 0 #000}
.stat-num{display:block;font-family:'Space Grotesk',sans-serif;font-size:3rem;font-weight:900;line-height:1;margin-bottom:.5rem;color:var(--accent)}
.stat-label{display:block;font-family:'IBM Plex Sans',sans-serif;font-size:.85rem;font-weight:600;color:#555}
.divider{height:3px;background:#000;margin:0 auto;max-width:1000px;width:calc(100% - 4rem)}
.features-band{padding:6rem 2rem;max-width:1000px;margin:0 auto}
.section-title{font-family:'Space Grotesk',sans-serif;font-weight:900;font-size:2.2rem;letter-spacing:-.02em;margin-bottom:3rem}
.features-list{display:flex;flex-direction:column;gap:0}
.feature-item{display:grid;grid-template-columns:80px 1fr;gap:2rem;padding:1.8rem 0;border-bottom:3px solid #000;align-items:start}
.feature-item:first-child{border-top:3px solid #000}
.fi-num{font-family:'Space Grotesk',sans-serif;font-weight:900;font-size:1.6rem;color:#FF6B00}
.fi-body h3{font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:1.2rem;margin-bottom:.4rem}
.fi-body p{font-family:'IBM Plex Sans',sans-serif;font-size:.95rem;line-height:1.6;color:#444;max-width:560px}
.cta-band{padding:6rem 2rem;max-width:1000px;margin:0 auto}
.cta-block{border:3px solid #000;padding:4rem 2rem;text-align:center;box-shadow:10px 10px 0 #000;background:#FF6B00;color:#000}
.cta-block h2{font-family:'Space Grotesk',sans-serif;font-weight:900;font-size:2rem;margin-bottom:.8rem}
.cta-block p{font-family:'IBM Plex Sans',sans-serif;font-size:1rem;margin-bottom:2rem;opacity:.8}
.cta-block .btn-solid{background:#000;color:#FF6B00;border-color:#000}
.footer{text-align:center;padding:2rem;font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:.8rem;border-top:3px solid #000;display:flex;justify-content:center;gap:.8rem;color:#555}
.footer-div{color:#ccc}
@media(max-width:768px){.hero-title{font-size:2.4rem}.stats-grid{grid-template-columns:repeat(2,1fr)}.feature-item{grid-template-columns:50px 1fr;gap:1rem}.nav{padding:1rem}.hero-band{padding:5rem 1.25rem 3rem}}
</style>
