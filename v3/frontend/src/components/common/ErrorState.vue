<template>
  <PanelCard>
    <p class="text-danger">{{ message }}</p>
  </PanelCard>
</template>

<script setup lang="ts">
import PanelCard from './PanelCard.vue'

defineProps<{ message: string }>()
</script>
