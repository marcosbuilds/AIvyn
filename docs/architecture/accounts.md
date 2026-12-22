# Contas e sessões

O frontend autentica a conta e envia a sessão nas chamadas protegidas. O backend valida a sessão e usa a conta associada para processar essas chamadas.

O backend mantém sessões e dispositivos como registros separados. O app inclui um fluxo de saída que encerra a sessão local e chama o endpoint de logout.
