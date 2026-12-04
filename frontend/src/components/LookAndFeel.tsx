import { useState } from "react";
import { BOARD_THEMES, applyBoardTheme, getBoardTheme, type BoardTheme } from "../prefs";
import { setSound, soundOn, sounds } from "../sound";
import Icon from "./Icon";

/** Board theme swatches and the sound switch. */
export default function LookAndFeel() {
  const [theme, setTheme] = useState<BoardTheme>(getBoardTheme());
  const [sound, setSnd] = useState(soundOn());
  return (
    <section className="card">
      <div className="card-title"><Icon name="board" size={18} /> Board & sound</div>
      <div className="swatches">
        {BOARD_THEMES.map((t) => (
          <button
            key={t.key}
            className={`swatch ${theme === t.key ? "on" : ""}`}
            onClick={() => {
              applyBoardTheme(t.key);
              setTheme(t.key);
              sounds.move();
            }}
          >
            <span className="swatch-board" style={{ ["--l" as string]: t.light, ["--d" as string]: t.dark }} />
            <span className="small">{t.name}</span>
          </button>
        ))}
      </div>
      <label className="toggle" style={{ marginTop: 12 }}>
        <input
          type="checkbox"
          checked={sound}
          onChange={(e) => {
            setSound(e.target.checked);
            setSnd(e.target.checked);
            if (e.target.checked) sounds.capture();
          }}
        />
        Move sounds
      </label>
    </section>
  );
}
