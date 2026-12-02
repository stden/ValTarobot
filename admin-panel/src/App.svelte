<script>
  import { Router, Route, link } from "svelte-spa-router";
  import { wrap } from "svelte-spa-router/wrap";
  
  // Import components
  import Navbar from "./components/Navbar.svelte";
  import Dashboard from "./routes/Dashboard.svelte";
  import BotTexts from "./routes/BotTexts.svelte";
  import TarotCards from "./routes/TarotCards.svelte";
  import OpenAIPrompts from "./routes/OpenAIPrompts.svelte";
  import Users from "./routes/Users.svelte";
  import Readings from "./routes/Readings.svelte";
  import Buttons from "./routes/Buttons.svelte";
  import Statistics from "./routes/Statistics.svelte";
  import APIDocumentation from "./routes/APIDocumentation.svelte";
  
  // Define routes
  const routes = {
    "/": Dashboard,
    "/bot-texts": BotTexts,
    "/tarot-cards": TarotCards,
    "/openai-prompts": OpenAIPrompts,
    "/users": Users,
    "/readings": Readings,
    "/buttons": Buttons,
    "/statistics": Statistics,
    "/api-docs": APIDocumentation,
    // Catch-all route for 404
    "*": wrap({
      component: Dashboard,
      props: { notFound: true }
    })
  };
</script>

<main>
  <Navbar />
  <div class="container mt-4">
    <Router {routes} />
  </div>
</main>

<style>
  :global(body) {
    background-color: var(--bs-dark);
    color: var(--bs-light);
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen-Sans, Ubuntu, Cantarell, 'Helvetica Neue', sans-serif;
  }
  
  :global(.card) {
    margin-bottom: 1.5rem;
    transition: transform 0.2s;
  }
  
  :global(.card:hover) {
    transform: translateY(-5px);
  }
</style>