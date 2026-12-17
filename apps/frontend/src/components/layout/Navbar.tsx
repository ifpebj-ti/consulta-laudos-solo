import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { VERSAO_APP } from '@/config/ambiente';
import { BrandMark } from './BrandMark';
import './Navbar.css';

const LINKS_ADMIN = [
  { to: '/power-user', rotulo: 'Analistas', ativo: (p: string) => p === '/power-user' },
  { to: '/analista', rotulo: 'Painel Analista', ativo: (p: string) => p === '/analista' || p.startsWith('/analista/') },
  { to: '/cliente/laudo', rotulo: 'Portal Cliente', ativo: (p: string) => p === '/cliente/laudo' },
  { to: '/cliente', rotulo: 'Consulta Pública', ativo: (p: string) => p === '/cliente' },
];

export function Navbar({ titulo }: { titulo: string }) {
  const { session, sair } = useAuth();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const isPowerUser = session?.role === 'POWER_USER';

  function aoSair() {
    sair();
    navigate('/', { replace: true });
  }

  return (
    <>
      <header className="navbar">
        <BrandMark />
        <span className="navbar__titulo">{titulo}</span>
        {isPowerUser && (
          <nav className="navbar__nav" aria-label="Navegação administrativa">
            {LINKS_ADMIN.map((item) => {
              const ativo = item.ativo(pathname);
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  className={`navbar__link ${ativo ? 'navbar__link--ativo' : ''}`.trim()}
                  aria-current={ativo ? 'page' : undefined}
                >
                  {item.rotulo}
                </Link>
              );
            })}
          </nav>
        )}
        <div className="navbar__conta">
          {session?.nome && <span className="navbar__usuario">{session.nome}</span>}
          <button type="button" className="navbar__sair" onClick={aoSair}>
            Sair
          </button>
        </div>
      </header>
      {session && (
        <div className="navbar-versao" aria-label="Versão da aplicação">
          <span>Versão {VERSAO_APP}</span>
        </div>
      )}
    </>
  );
}
