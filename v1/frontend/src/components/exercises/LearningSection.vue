<template>
  <section class="split">
    <article class="panel stack">
      <div>
        <h2>Single Call</h2>
        <p class="muted">Input → Model → Output</p>
      </div>
      <p>A single call works well when one request can produce the final answer immediately.</p>
      <ul>
        <li>Summarisation</li>
        <li>Translation</li>
        <li>Classification</li>
        <li>Rewriting</li>
        <li>One-time extraction</li>
      </ul>
    </article>

    <article class="panel stack">
      <div>
        <h2>Agent Loop</h2>
        <p class="muted">Goal → Decide → Act → Observe → Repeat → Finish</p>
      </div>
      <p>An agent loop is useful when the system must act, check results, and continue until a condition is met.</p>
      <ul>
        <li>Running and repairing tests</li>
        <li>Monitoring tasks</li>
        <li>Using tools</li>
        <li>Searching several sources</li>
        <li>Repeating actions until a condition is satisfied</li>
      </ul>
    </article>
  </section>
</template>
