import tkinter as tk

class BitStrip(tk.Frame):
    def __init__(self, parent, bits: list[str], marks: list[int] | None = None):
        super().__init__(parent)
        self.bit_width = len(bits)
        if self.bit_width not in (4, 8, 16):
            raise ValueError("仅支持 4、8、16 位")
        self.labels = []
        for i in range(self.bit_width):
            lab = tk.Label(
                self,
                text=bits[i],
                width=4,
                height=2,
                relief="solid",
                font=("Consolas", 14)
            )
            lab.grid(row=0, column=i, padx=3)
            self.labels.append(lab)

        if marks is not None:
            for pos in marks:
                if 0 <= pos < self.bit_width:
                    self.labels[pos]["bg"] = "#77bbff"

    def set_bits(self, bit_str: str):
        if len(bit_str) != self.bit_width:
            raise ValueError(f"比特串长度需要等于 {self.bit_width}")
        for i in range(self.bit_width):
            self.labels[i]["text"] = bit_str[i]
            self.labels[i]["bg"] = "white"

    def mark_sign_bit(self):
        self.labels[0]["bg"] = "#ff7777"

    def highlight_inverse(self, bit_str: str):
        self.set_bits(bit_str)
        self.mark_sign_bit()
        for i in range(1, self.bit_width):
            self.labels[i]["bg"] = "#ffff99"

    def highlight_carry(self, bit_str: str, carry_positions: list[int]):
        self.set_bits(bit_str)
        self.mark_sign_bit()
        for pos in carry_positions:
            if 0 <= pos < self.bit_width:
                self.labels[pos]["bg"] = "#77bbff"
