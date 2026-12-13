/*
Guillermo Aix García, 58479010S, Ángel Luis Perales
Alejandro Bernabéu Moreno, 49446484A, Ángel Luis Perales
*/
#include "types.h"
#include "defs.h"
#include "param.h"
#include "memlayout.h"
#include "mmu.h"
#include "proc.h"
#include "x86.h"
#include "traps.h"
#include "spinlock.h"

#define PF_PRESENT 0x1 // 0 = pagina no presente, 1 = violacion de proteccion
#define PF_WRITE 0x2   // 1 = escritura, 0 = lectura
#define PF_USER 0x4    // 1 = modo usuario (CPL=3), 0 = modo nucleo
#define PF_RSWR 0x8    // 1 = bits reservados a 1
#define PF_IFETCH 0x10 // 1 = instruction fetch

// Interrupt descriptor table (shared by all CPUs).
struct gatedesc idt[256];
extern uint vectors[]; // in vectors.S: array of 256 entry pointers
struct spinlock tickslock;
uint ticks;

extern int mappages(pde_t *pgdir, void *va, uint size, uint pa, int perm);

void tvinit(void) {
  int i;

  for (i = 0; i < 256; i++)
    SETGATE(idt[i], 0, SEG_KCODE << 3, vectors[i], 0);
  SETGATE(idt[T_SYSCALL], 1, SEG_KCODE << 3, vectors[T_SYSCALL], DPL_USER);

  initlock(&tickslock, "time");
}

void idtinit(void) { lidt(idt, sizeof(idt)); }

// PAGEBREAK: 41
void trap(struct trapframe *tf) {
  if (tf->trapno == T_SYSCALL) {
    if (myproc()->killed)
      exit(tf->trapno + 1);
    myproc()->tf = tf;
    syscall();
    if (myproc()->killed)
      exit(tf->trapno + 1);
    return;
  }

  switch (tf->trapno) {
  case T_IRQ0 + IRQ_TIMER:
    if (cpuid() == 0) {
      acquire(&tickslock);
      ticks++;
      wakeup(&ticks);
      release(&tickslock);
    }
    lapiceoi();
    break;
  case T_IRQ0 + IRQ_IDE:
    ideintr();
    lapiceoi();
    break;
  case T_IRQ0 + IRQ_IDE + 1:
    // Bochs generates spurious IDE1 interrupts.
    break;
  case T_IRQ0 + IRQ_KBD:
    kbdintr();
    lapiceoi();
    break;
  case T_IRQ0 + IRQ_COM1:
    uartintr();
    lapiceoi();
    break;
  case T_IRQ0 + 7:
  case T_IRQ0 + IRQ_SPURIOUS:
    cprintf("cpu%d: spurious interrupt at %x:%x\n", cpuid(), tf->cs, tf->eip);
    lapiceoi();
    break;

  case T_PGFLT: {
    uint va = rcr2();
    struct proc *p = myproc();
    int in_kernel = ((tf->cs & 3) == 0);

    if (p != 0 && va < p->sz && (tf->err & PF_PRESENT) == 0 &&
        (tf->err & PF_RSWR) == 0 &&
        (!in_kernel || ((tf->err & PF_IFETCH) == 0 && va >= PGSIZE))) {
      char *mem = kalloc();
      if (mem != 0) {
        memset(mem, 0, PGSIZE);
        int mapInt = mappages(p->pgdir, (char *)PGROUNDDOWN(va), PGSIZE,
                              V2P(mem), PTE_W | PTE_U);
        if (mapInt == 0)
          break;
        kfree(mem);
      }
    }
    goto bad_trap;
  }

  // PAGEBREAK: 13
  default:
  bad_trap:
    if (myproc() == 0 || (tf->cs & 3) == 0) {
      // In kernel, it must be our mistake.
      cprintf("unexpected trap %d from cpu %d eip %x (cr2=0x%x)\n", tf->trapno,
              cpuid(), tf->eip, rcr2());
      panic("trap");
    }
    // In user space, assume process misbehaved.
    cprintf("pid %d %s: trap %d err %d on cpu %d "
            "eip 0x%x addr 0x%x--kill proc\n",
            myproc()->pid, myproc()->name, tf->trapno, tf->err, cpuid(),
            tf->eip, rcr2());
    myproc()->killed = 1;
  }

  // Force process exit if it has been killed and is in user space.
  // (If it is still executing in the kernel, let it keep running
  // until it gets to the regular system call return.)
  if (myproc() && myproc()->killed && (tf->cs & 3) == DPL_USER)
    exit(tf->trapno + 1);

  // Force process to give up CPU on clock tick.
  // If interrupts were on while locks held, would need to check nlock.
  if (myproc() && myproc()->state == RUNNING &&
      tf->trapno == T_IRQ0 + IRQ_TIMER)
    yield();

  // Check if the process has been killed since we yielded
  if (myproc() && myproc()->killed && (tf->cs & 3) == DPL_USER)
    exit(tf->trapno + 1);
}
