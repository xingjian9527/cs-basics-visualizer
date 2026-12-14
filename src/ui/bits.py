import tkinter as tk

class BitStrip(tk.Frame):
    def __init__(self, parent, bit_width=8):
        super().__init__(parent)
        self.bit_width = bit_width
        self.labels = []
        for i in range(bit_width):
            lab = tk.Label(
                self,
                text="0",
                width=4,
                height=2,
                relief="solid",
                font=("Consolas", 14)
            )
            lab.grid(row=0, column=i, padx=3)
            self.labels.append(lab)

    def set_bits(self, bit_str: str):
        for i in range(self.bit_width):
            self.labels[i]["text"] = bit_str[i]
            self.labels[i]["bg"] = "white"
    def mark_sign_bit(self):
        self.labels[0]["bg"] = "#ff7777"
