<template>
  <div class="settings-page">
    <div class="settings-header">
      <h1>Settings</h1>
      <p>Choose which model AI-Agent Demo v5 uses for chat and Dark Factory tasks.</p>
    </div>

    <div class="settings-card">
      <div class="settings-row">
        <div>
          <div class="settings-label">Active Model</div>
          <div class="settings-subtle">Current runtime model for all new LLM calls.</div>
        </div>
        <span v-if="activeModel" class="active-chip">{{ activeModel }}</span>
      </div>

      <label class="settings-field">
        <span>Model</span>
        <select v-model="selectedModel" :disabled="saving || loading">
          <option v-for="model in models" :key="model.id" :value="model.id">
            {{ model.label }} · {{ model.provider }}
          </option>
        </select>
      </label>

      <div v-if="selectedMeta" class="model-card">
        <div class="model-head">
          <strong>{{ selectedMeta.label }}</strong>
          <span class="model-kind">{{ selectedMeta.kind }}</span>
        </div>
        <p class="model-provider">{{ selectedMeta.provider }}</p>
        <p class="model-id">{{ selectedMeta.id }}</p>
        <div class="cap-grid">
          <div class="cap-item">
            <span class="cap-label">Pricing</span>
            <span :class="['cap-chip', selectedMeta.pricing === 'free' ? 'chip-free' : selectedMeta.pricing === 'local' ? 'chip-local' : 'chip-paid']">
              {{ selectedMeta.pricing }}
            </span>
          </div>
          <div class="cap-item">
            <span class="cap-label">Vision</span>
            <span :class="['cap-chip', selectedMeta.vision === 'yes' ? 'chip-yes' : 'chip-no']">
              {{ selectedMeta.vision === 'yes' ? 'Image supported' : 'Text only' }}
            </span>
          </div>
          <div class="cap-item cap-item--full">
            <span class="cap-label">App Input Types</span>
            <span class="cap-text">{{ formatInputs(selectedMeta.input_types) }}</span>
          </div>
          <div class="cap-item cap-item--full">
            <span class="cap-label">Best For</span>
            <span class="cap-text">{{ selectedMeta.best_for }}</span>
          </div>
        </div>
      </div>

      <div class="settings-actions">
        <button class="btn-primary" :disabled="saving || loading || !selectedModel || selectedModel === activeModel" @click="saveModel">
          {{ saving ? 'Saving...' : 'Save Model' }}
        </button>
        <span v-if="saved" class="status-ok">Saved</span>
      </div>

      <p v-if="error" class="status-error">{{ error }}</p>
    </div>

    <div class="settings-card">
      <div class="settings-label">Model Capability Matrix</div>
      <div class="settings-subtle">This shows which input types each model can handle in this app.</div>

      <div class="matrix-wrap">
        <table class="matrix-table">
          <thead>
            <tr>
              <th>Model</th>
              <th>Pricing</th>
              <th>Text</th>
              <th>Images</th>
              <th>PDF/DOCX/TXT/MD</th>
              <th>Best For</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="model in models" :key="model.id" :class="{ 'is-active': model.id === activeModel }">
              <td>
                <div class="matrix-model">{{ model.label }}</div>
                <div class="matrix-model-id">{{ model.id }}</div>
              </td>
              <td>
                <span :class="['cap-chip', model.pricing === 'free' ? 'chip-free' : model.pricing === 'local' ? 'chip-local' : 'chip-paid']">
                  {{ model.pricing }}
                </span>
              </td>
              <td><span class="cap-chip chip-yes">Yes</span></td>
              <td>
                <span :class="['cap-chip', model.vision === 'yes' ? 'chip-yes' : 'chip-no']">
                  {{ model.vision === 'yes' ? 'Yes' : 'No' }}
                </span>
              </td>
              <td><span class="cap-chip chip-yes">Yes*</span></td>
              <td>{{ model.best_for }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="matrix-notes">
        <p>`Yes*` means the app extracts text from PDF, DOCX, MD, and TXT files before sending it to the model.</p>
        <p>Models marked `No` under Images cannot directly inspect uploaded images. NVIDIA Nemotron 3 Ultra (free) is one of those text-only models.</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '../api/client'

type ModelMeta = {
  id: string
  label: string
  provider: string
  kind: string
  pricing: string
  input_types: string
  vision: string
  best_for: string
}

const loading = ref(false)
const saving = ref(false)
const saved = ref(false)
const error = ref('')
const activeModel = ref('')
const selectedModel = ref('')
const models = ref<ModelMeta[]>([])

const selectedMeta = computed(() => models.value.find((model) => model.id === selectedModel.value) || null)

function formatInputs(value: string) {
  return value.split(',').map((item) => item.trim()).join(', ')
}

async function loadSettings() {
  loading.value = true
  error.value = ''
  try {
    const result = await api.getModelSettings()
    activeModel.value = result.active_model
    selectedModel.value = result.active_model
    models.value = result.available_models || []
  } catch (e: any) {
    error.value = e.message || 'Failed to load settings'
  } finally {
    loading.value = false
  }
}

async function saveModel() {
  if (!selectedModel.value) return
  saving.value = true
  saved.value = false
  error.value = ''
  try {
    const result = await api.setActiveModel(selectedModel.value)
    activeModel.value = result.active_model
    selectedModel.value = result.active_model
    models.value = result.available_models || models.value
    saved.value = true
  } catch (e: any) {
    error.value = e.message || 'Failed to save model'
  } finally {
    saving.value = false
  }
}

onMounted(loadSettings)
</script>

<style scoped>
.settings-page { padding: 1.25rem; display: grid; gap: 1rem; max-width: 980px; }
.settings-header h1 { margin: 0; font-size: 1.3rem; }
.settings-header p { margin: 0.2rem 0 0; font-size: 0.85rem; color: #8ba5c2; }

.settings-card { display: grid; gap: 1rem; background: rgba(14, 22, 34, 0.92); border: 1px solid rgba(34, 52, 73, 0.3); border-radius: 16px; padding: 1rem; }
.settings-row { display: flex; justify-content: space-between; gap: 1rem; align-items: center; }
.settings-label { font-size: 0.92rem; font-weight: 700; }
.settings-subtle { margin-top: 0.15rem; font-size: 0.78rem; color: #8ba5c2; }
.active-chip { font-size: 0.72rem; padding: 0.25rem 0.55rem; border-radius: 999px; background: rgba(14, 165, 233, 0.12); color: #8dd8ff; font-weight: 700; }

.settings-field { display: grid; gap: 0.3rem; }
.settings-field span { font-size: 0.78rem; font-weight: 600; color: #8ba5c2; }
.settings-field select { font-size: 0.9rem; }

.model-card { display: grid; gap: 0.35rem; padding: 0.85rem; border-radius: 12px; background: rgba(8, 15, 24, 0.68); border: 1px solid rgba(34, 52, 73, 0.2); }
.model-head { display: flex; justify-content: space-between; gap: 0.75rem; align-items: center; }
.model-kind { font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.06em; color: #ffb88a; }
.model-provider { margin: 0; font-size: 0.78rem; color: #8ba5c2; }
.model-id { margin: 0; font-size: 0.78rem; color: #7fbbff; word-break: break-all; }

.cap-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.75rem; margin-top: 0.25rem; }
.cap-item { display: grid; gap: 0.2rem; }
.cap-item--full { grid-column: 1 / -1; }
.cap-label { font-size: 0.72rem; color: #8ba5c2; text-transform: uppercase; letter-spacing: 0.05em; }
.cap-text { font-size: 0.82rem; color: #d7e3f0; }
.cap-chip { display: inline-flex; width: fit-content; padding: 0.15rem 0.45rem; border-radius: 999px; font-size: 0.68rem; font-weight: 700; }
.chip-free { background: rgba(34, 197, 94, 0.12); color: #6ee7a0; }
.chip-local { background: rgba(168, 85, 247, 0.12); color: #d8b4fe; }
.chip-paid { background: rgba(245, 158, 11, 0.12); color: #fcd34d; }
.chip-yes { background: rgba(14, 165, 233, 0.12); color: #8dd8ff; }
.chip-no { background: rgba(239, 68, 68, 0.12); color: #fca5a5; }

.settings-actions { display: flex; align-items: center; gap: 0.65rem; }
.btn-primary {
  padding: 0.55rem 1rem;
  border: none;
  border-radius: 10px;
  background: linear-gradient(135deg, #ff8a4c, #ff6b4a);
  color: #fff;
  font-weight: 700;
  cursor: pointer;
}
.btn-primary:disabled { opacity: 0.4; cursor: default; }
.status-ok { font-size: 0.78rem; color: #6ee7a0; font-weight: 600; }
.status-error { margin: 0; font-size: 0.82rem; color: #fca5a5; }

.matrix-wrap { overflow-x: auto; }
.matrix-table { width: 100%; border-collapse: collapse; font-size: 0.82rem; }
.matrix-table th,
.matrix-table td { text-align: left; padding: 0.7rem 0.6rem; border-bottom: 1px solid rgba(34, 52, 73, 0.2); vertical-align: top; }
.matrix-table th { font-size: 0.72rem; color: #8ba5c2; text-transform: uppercase; letter-spacing: 0.05em; }
.matrix-model { font-weight: 700; color: #e8edf4; }
.matrix-model-id { margin-top: 0.18rem; font-size: 0.72rem; color: #7f93aa; word-break: break-all; }
.is-active { background: rgba(14, 165, 233, 0.04); }

.matrix-notes { display: grid; gap: 0.25rem; font-size: 0.78rem; color: #8ba5c2; }
.matrix-notes p { margin: 0; }

@media (max-width: 720px) {
  .cap-grid { grid-template-columns: 1fr; }
}
</style>
