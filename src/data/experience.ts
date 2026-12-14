export type Supervisor = {
  name: string;
  url?: string;
};

export type WorkItem = {
  role: string;
  org: string;
  orgUrl?: string;
  period: string;
  description?: string;
  supervisors?: Supervisor[];
};

export const work: WorkItem[] = [
  {
    role: "Robotic Research",
    org: "NVIDIA GEAR",
    orgUrl: "https://research.nvidia.com/labs/gear/",
    period: "May 2026 – Present",
    description:
      "I develop models that learn from video and help robots recover when an action fails. My work includes GR00T 2, Flora, and Vesta.",
    supervisors: [{ name: "Jim Fan", url: "https://jimfan.me/" }],
  },
  {
    role: "Embodied Intern",
    org: "Alibaba DAMO Academy",
    period: "Aug 2023 – May 2026",
    description:
      "Through the Alibaba Talent Program, I worked on VideoLLaMA, MMR1, RynnVLA, and RynnBrain.",
    supervisors: [
      { name: "Xin Li", url: "https://lixin4ever.github.io/" },
      { name: "Deli Zhao", url: "https://zhaodeli.github.io/" },
    ],
  },
  {
    role: "Research Officer",
    org: "StatNLP Lab, SUTD",
    period: "Sep 2021 – Aug 2023",
    description:
      "I built Tell2Design to study how models can turn written instructions into floor plans.",
    supervisors: [{ name: "Prof. Wei Lu", url: "https://dr.ntu.edu.sg/entities/person/Wei-Lu" }],
  },
];
