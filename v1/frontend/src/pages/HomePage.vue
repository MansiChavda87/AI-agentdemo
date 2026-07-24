<template>
  <section class="stack">
    <div class="panel stack">
      <h1>Single AI Call vs Agent Loop</h1>
      <p>
        This demo helps you classify common AI tasks and understand when a model can answer in one shot versus when a system must
        observe outcomes and keep going.
      </p>
      <div class="button-row">
        <RouterLink class="btn btn-primary" to="/exercise">Start Exercises</RouterLink>
        <RouterLink class="btn btn-secondary" to="/agent-demo">Watch Agent Demo</RouterLink>
      </div>
    </div>

    <LearningSection />
  </section>
</template>

<script setup lang="ts">
import LearningSection from '../components/exercises/LearningSection.vue'
</script>
