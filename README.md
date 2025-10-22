# MidiSelector

Router MIDI para Linux que permite gestionar múltiples instrumentos virtuales en Carla con cambio rápido entre puertos.
Generación del código asistido por IA.

## 🎹 Características Principales

- **Conmutación rápida**: Cambia entre salidas MIDI con teclas del PC
- **Sustain global**: Pedal de sustain aplicado a todos los puertos para transiciones fluidas
- **Volumen maestro separado**: Control de volumen (CC7) en salida independiente
- **Sin notas colgadas**: Gestión automática de note-off al cambiar de puerto

## 🚀 Uso Rápido

```bash
# Instalar dependencias
pip install mido pynput

# Ejecutar
python midiselector.py
