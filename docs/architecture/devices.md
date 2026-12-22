# Dispositivos

O frontend e o backend mantêm conta e dispositivo como registros distintos. O estado de conexão exibido pelo app vem do backend e do agente local.

## Aprovação

Os pedidos de pareamento chegam ao agente do PC, que apresenta a decisão local. Após aprovação, o backend autoriza o dispositivo. O app apresenta estados de procura, espera de aprovação, conexão, indisponibilidade e tentativa de reconexão.

## Controle

O estado de conexão exibido pelo app não representa o resultado de uma operação local.
