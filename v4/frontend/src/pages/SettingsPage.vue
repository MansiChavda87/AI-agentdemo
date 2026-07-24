<template>
  <section class="stack">
    <div class="panel-card stack">
      <h1>Settings</h1>
      <p>Model, workspace, and safety settings for the NightMule board.</p>
      <ul>
        <li>Provider: {{ store.modelInfo?.provider || 'ollama' }}</li>
        <li>Model: {{ store.modelInfo?.model || 'qwen3:8b' }}</li>
        <li>Ollama available: {{ store.modelInfo?.ollama_available ? 'yes' : 'fallback mode' }}</li>
      </ul>
    </div>
  </section>
</template>

<script setup lang="ts">
import { useTaskStore } from '../stores/taskStore'

const store = useTaskStore()
</script>
