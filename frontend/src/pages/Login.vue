<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import gsap from 'gsap'
import { useI18n } from '../i18n'

const router = useRouter()
const { t } = useI18n()
const mode = ref<'login' | 'register'>('login')
const form = reactive({ email: '', password: '', confirm: '' })
const submitted = ref(false)

function toggle() {
  mode.value = mode.value === 'login' ? 'register' : 'login'
  form.confirm = ''
  submitted.value = false
  gsap.from('.auth-card', { y: 20, opacity: 0, duration: 0.4, ease: 'power3.out' })
}

function handleSubmit() {
  submitted.value = true
  if (!form.email || !form.password) return
  if (mode.value === 'register' && form.password !== form.confirm) return
  router.push('/dashboard')
}

onMounted(() => {
  gsap.timeline({ defaults: { ease: 'power4.out' } })
    .from('.auth-nav', { y: -40, opacity: 0, duration: 0.5 })
    .from('.auth-card', { y: 40, opacity: 0, duration: 0.6 }, '-=0.1')
})
</script>

<template>
  <div class="auth-page">

    <nav class="auth-nav">
      <span class="auth-logo" @click="router.push('/')">ZHIYUTONG<span class="auth-dot">.</span></span>
    </nav>

    <div class="auth-center">
      <div class="auth-card">

        <div class="auth-tabs">
          <button :class="['tab', { active: mode === 'login' }]" @click="mode = 'login'">{{ t('auth.signin') }}</button>
          <button :class="['tab', { active: mode === 'register' }]" @click="mode = 'register'">{{ t('auth.register') }}</button>
        </div>

        <form class="auth-form" @submit.prevent="handleSubmit">
          <div class="field">
            <label class="field-label">{{ t('auth.email') }}</label>
            <input v-model="form.email" type="email" class="field-input" :placeholder="t('auth.placeholder.email')" />
            <span v-if="submitted && !form.email" class="field-err">{{ t('auth.err.required') }}</span>
          </div>

          <div class="field">
            <label class="field-label">{{ t('auth.password') }}</label>
            <input v-model="form.password" type="password" class="field-input" :placeholder="t('auth.placeholder.pass')" />
            <span v-if="submitted && !form.password" class="field-err">{{ t('auth.err.required') }}</span>
          </div>

          <div v-if="mode === 'register'" class="field">
            <label class="field-label">{{ t('auth.confirm') }}</label>
            <input v-model="form.confirm" type="password" class="field-input" :placeholder="t('auth.placeholder.confirm')" />
            <span v-if="submitted && form.password !== form.confirm" class="field-err">{{ t('auth.err.mismatch') }}</span>
          </div>

          <button type="submit" class="btn-solid btn-full">
            {{ mode === 'login' ? t('auth.btn.signin') : t('auth.btn.register') }}
          </button>
        </form>

        <p class="auth-switch">
          {{ mode === 'login' ? t('auth.switch.no') : t('auth.switch.have') }}
          <button class="switch-btn" @click="toggle">
            {{ mode === 'login' ? t('auth.switch.to.register') : t('auth.switch.to.signin') }}
          </button>
        </p>
      </div>
    </div>

    <footer class="auth-footer">
      <span @click="router.push('/')">{{ t('auth.back') }}</span>
    </footer>
  </div>
</template>

<style>
.auth-page{min-height:100dvh;background:#FFFDF0;display:flex;flex-direction:column}

/* Nav */
.auth-nav{padding:1.5rem 2rem;border-bottom:3px solid #000;background:#FFFDF0}
.auth-logo{font-family:'Space Grotesk',sans-serif;font-weight:900;font-size:1.3rem;letter-spacing:-.03em;cursor:pointer}
.auth-dot{color:#FF6B00}

/* Center */
.auth-center{flex:1;display:flex;align-items:center;justify-content:center;padding:2rem}

/* Card */
.auth-card{border:3px solid #000;box-shadow:10px 10px 0 #000;background:#FFFDF0;width:100%;max-width:460px;padding:2.5rem}
.auth-card:hover{transform:none}

/* Tabs */
.auth-tabs{display:grid;grid-template-columns:1fr 1fr;border:3px solid #000;margin-bottom:2rem}
.tab{font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:.85rem;background:#FFFDF0;border:none;padding:12px;cursor:pointer;transition:background .15s;color:#666}
.tab.active{background:#000;color:#FF6B00}
.tab:first-child{border-right:3px solid #000}

/* Form */
.auth-form{display:flex;flex-direction:column;gap:1.5rem}
.field{display:flex;flex-direction:column;gap:.4rem}
.field-label{font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:.75rem;color:#555;letter-spacing:.03em}
.field-input{font-family:'IBM Plex Sans',sans-serif;font-size:.95rem;padding:12px 14px;border:3px solid #000;background:#FFFDF0;color:#000;outline:none;transition:border-color .15s}
.field-input:focus{border-color:#FF6B00}
.field-input::placeholder{color:#bbb}
.field-err{font-family:'IBM Plex Sans',sans-serif;font-size:.78rem;color:#FF6B00;font-weight:600}
.btn-full{width:100%;justify-content:center;font-size:.9rem;padding:14px}

/* Switch */
.auth-switch{font-family:'IBM Plex Sans',sans-serif;font-size:.85rem;color:#666;text-align:center;margin-top:1.5rem}
.switch-btn{font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:.85rem;background:none;border:none;color:#FF6B00;cursor:pointer;margin-left:.3rem;text-decoration:underline;text-underline-offset:3px}

/* Footer */
.auth-footer{text-align:center;padding:1.5rem;border-top:3px solid #000}
.auth-footer span{font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:.8rem;color:#000;cursor:pointer;transition:color .15s}
.auth-footer span:hover{color:#FF6B00}

@media(max-width:480px){
  .auth-card{padding:1.5rem;box-shadow:6px 6px 0 #000}
}
</style>
