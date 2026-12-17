import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { AuthProvider } from '@/context/AuthContext';
import { Navbar } from './Navbar';
import { tokenComExpiracao } from '@/test/utilitarios';

const CHAVE_AUTH = 'consulta-laudos-solo:auth';

describe('Navbar', () => {
  it('exibe título, nome do usuário e versão abaixo da navbar, e ao sair limpa sessão navegando para /', async () => {
    sessionStorage.setItem(
      CHAVE_AUTH,
      JSON.stringify({
        token: tokenComExpiracao(3600),
        role: 'ANALISTA',
        nome: 'Carla Andrade',
      }),
    );

    const usuario = userEvent.setup();
    render(
      <MemoryRouter initialEntries={['/analista']}>
        <AuthProvider>
          <Routes>
            <Route path="/" element={<p>Página Inicial</p>} />
            <Route path="/analista" element={<Navbar titulo="Módulo do Analista" />} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );

    expect(screen.getByText('Módulo do Analista')).toBeInTheDocument();
    expect(screen.getByText('Carla Andrade')).toBeInTheDocument();
    expect(screen.getByLabelText('Versão da aplicação')).toHaveTextContent(/^Versão v\d+/);

    await usuario.click(screen.getByRole('button', { name: 'Sair' }));

    expect(await screen.findByText('Página Inicial')).toBeInTheDocument();
    expect(sessionStorage.getItem(CHAVE_AUTH)).toBeNull();
  });

  it('não exibe a versão quando não há sessão ativa', () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <Navbar titulo="Módulo Público" />
        </AuthProvider>
      </MemoryRouter>,
    );

    expect(screen.queryByLabelText('Versão da aplicação')).not.toBeInTheDocument();
  });

  it('exibe links de acesso total apenas para POWER_USER sem expor texto PowerUser', () => {
    sessionStorage.setItem(
      CHAVE_AUTH,
      JSON.stringify({
        token: tokenComExpiracao(3600),
        role: 'POWER_USER',
        nome: 'Administrador',
      }),
    );

    const viewPu = render(
      <MemoryRouter initialEntries={['/power-user']}>
        <AuthProvider>
          <Navbar titulo="Administração" />
        </AuthProvider>
      </MemoryRouter>,
    );

    const nav = screen.getByRole('navigation', { name: 'Navegação administrativa' });
    expect(nav).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Analistas' })).toHaveAttribute('href', '/power-user');
    expect(screen.getByRole('link', { name: 'Painel Analista' })).toHaveAttribute('href', '/analista');
    expect(screen.getByRole('link', { name: 'Portal Cliente' })).toHaveAttribute('href', '/cliente/laudo');
    expect(screen.getByRole('link', { name: 'Consulta Pública' })).toHaveAttribute('href', '/cliente');
    expect(screen.queryByText(/PowerUser/i)).not.toBeInTheDocument();

    viewPu.unmount();

    sessionStorage.setItem(
      CHAVE_AUTH,
      JSON.stringify({
        token: tokenComExpiracao(3600),
        role: 'ANALISTA',
        nome: 'Carla Andrade',
      }),
    );

    render(
      <MemoryRouter initialEntries={['/analista']}>
        <AuthProvider>
          <Navbar titulo="Módulo do Analista" />
        </AuthProvider>
      </MemoryRouter>,
    );

    expect(screen.queryByRole('navigation', { name: 'Navegação administrativa' })).not.toBeInTheDocument();
  });
});
