<template>
  <div class="card">
    <p class="error-text">{{ message }}</p>
  </div>
</template>

<script setup lang="ts">
defineProps<{ message: string }>()
</script>
