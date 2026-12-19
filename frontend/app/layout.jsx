import './style.css';
import './responsive.css';
export const metadata = { title: 'DocLens — Document Intelligence', description: 'Explore documents with grounded answers and visual evidence.' };
export default function Layout({children}) {
  return <html lang="en"><body>{children}</body></html>;
}
