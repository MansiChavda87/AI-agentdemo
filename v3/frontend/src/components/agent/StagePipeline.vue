<template>
  <div class="pipeline">
    <article v-for="stage in stages" :key="stage" class="pipeline-card" :class="{ active: currentStage === stage }">
      <div class="meta-line">{{ stage }}</div>
      <StatusPill :status="statusForStage(stage)" />
    </article>
  </div>
</template>

<script setup lang="ts">
import StatusPill from '../common/StatusPill.vue'

const props = defineProps<{
  currentStage: string
  taskStatus: string
}>()

const stages = ['task', 'plan', 'build', 'test', 'review', 'browser_qa', 'human_gate']

function statusForStage(stage: string) {
  if (props.currentStage === stage) return props.taskStatus
  if (stages.indexOf(stage) < stages.indexOf(props.currentStage)) return 'passed'
  if (stage === 'browser_qa' && props.currentStage !== 'browser_qa' && props.currentStage !== 'human_gate') return 'pending'
  return 'pending'
}
</script>
