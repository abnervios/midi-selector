import argparse
from .ui.app import App


def main():
    parser = argparse.ArgumentParser(description="MIDI Selector")
    parser.add_argument("-p", "--preset", type=str, default=None,
                        help="Nombre del preset a cargar (sin .json)")
    parser.add_argument("-s", "--start", action="store_true",
                        help="Iniciar el ruteo automáticamente")
    args = parser.parse_args()

    app = App(preset_name=args.preset, start=args.start)
    app.run()


if __name__ == "__main__":
    main()
