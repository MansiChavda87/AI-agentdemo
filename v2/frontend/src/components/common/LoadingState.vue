<template>
  <PanelCard>
    <p>{{ message }}</p>
  </PanelCard>
</template>

<script setup lang="ts">
import PanelCard from './PanelCard.vue'

defineProps<{ message: string }>()
</script>
