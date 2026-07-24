<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">AI Call vs Agent Loop</div>
      <p class="muted">A small interactive demo for seeing when one model call is enough and when a loop is required.</p>
      <nav class="nav-links" aria-label="Main navigation">
        <RouterLink class="nav-link" to="/">Home</RouterLink>
        <RouterLink class="nav-link" to="/exercise">Exercise</RouterLink>
        <RouterLink class="nav-link" to="/agent-demo">Agent Loop Demo</RouterLink>
        <RouterLink class="nav-link" to="/attempts">Previous Attempts</RouterLink>
      </nav>
    </aside>

    <div class="content-area">
      <header class="header">
        <strong>Learn by classifying examples and watching a safe agent loop simulation.</strong>
      </header>
      <main class="main-content">
        <RouterView />
      </main>
      <footer class="footer">Built as a teaching demo with fallback explanations when Ollama is unavailable.</footer>
    </div>
  </div>
</template>
