import { createRoot } from 'react-dom/client';
import { SimulationWorkspace } from './SimulationWorkspace';
const root = document.getElementById('root');
if (root) createRoot(root).render(<>
  <h1>WP-B simulation harness</h1>
  <p>Reference Python engine with mock semantic validation. Team shell integration is pending.</p>
  <SimulationWorkspace />
</>);
