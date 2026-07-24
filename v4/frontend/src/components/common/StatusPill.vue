<template>
  <span class="status-pill" :class="`status-${status}`">{{ label }}</span>
</template>

<script setup lang="ts">
const props = defineProps<{
  status: string
  label?: string
}>()

const label = props.label || props.status.replaceAll('_', ' ')
</script>
