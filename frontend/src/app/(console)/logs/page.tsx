import { Clock, Globe2, FileAudio, PlayCircle, Bot, User } from "lucide-react";

export default function LogsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-gray-900">
          Conversation Logs
        </h1>
        <p className="mt-1 text-sm text-gray-500">
          Review detailed transcripts, AI summaries, and audio recordings of student engagements.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Left Column - List of Logs */}
        <div className="lg:col-span-1 border border-gray-200 bg-white rounded-xl shadow-sm overflow-hidden flex flex-col h-[calc(100vh-12rem)]">
          <div className="p-4 border-b border-gray-200">
            <h2 className="font-semibold text-gray-900">Recent Calls</h2>
          </div>
          <div className="overflow-y-auto flex-1 divide-y divide-gray-100">
            {[
              { id: "LOG-1029", name: "Aarav Patel", date: "Today, 10:45 AM", duration: "02:34", status: "Completed" },
              { id: "LOG-1028", name: "Diya Sharma", date: "Today, 09:15 AM", duration: "00:45", status: "Voicemail" },
              { id: "LOG-1027", name: "Vihaan Singh", date: "Yesterday, 04:30 PM", duration: "05:12", status: "Completed" },
              { id: "LOG-1026", name: "Aditi Rao", date: "Yesterday, 02:15 PM", duration: "00:00", status: "No Answer" },
            ].map((log, i) => (
              <div key={log.id} className={`p-4 cursor-pointer hover:bg-gray-50 transition-colors ${i === 0 ? 'bg-blue-50/50' : ''}`}>
                <div className="flex justify-between items-start mb-1">
                  <span className="font-medium text-gray-900 text-sm">{log.name}</span>
                  <span className={`text-xs font-medium px-2 py-0.5 rounded-md ${
                    log.status === 'Completed' ? 'bg-green-100 text-green-700' :
                    log.status === 'Voicemail' ? 'bg-yellow-100 text-yellow-700' :
                    'bg-gray-100 text-gray-700'
                  }`}>
                    {log.status}
                  </span>
                </div>
                <div className="text-xs text-gray-500 flex items-center justify-between mt-2">
                  <span>{log.date}</span>
                  <span className="flex items-center gap-1"><Clock className="h-3 w-3" /> {log.duration}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right Column - Detail View */}
        <div className="lg:col-span-2 space-y-6">
          <div className="border border-gray-200 bg-white rounded-xl shadow-sm p-6">
            <div className="flex justify-between items-start mb-6">
              <div>
                <h2 className="text-xl font-bold text-gray-900">Aarav Patel</h2>
                <div className="flex items-center gap-4 mt-2 text-sm text-gray-500">
                  <span className="flex items-center gap-1"><Globe2 className="h-4 w-4" /> Hindi (Detected)</span>
                  <span className="flex items-center gap-1"><Clock className="h-4 w-4" /> 02:34 duration</span>
                  <span className="flex items-center gap-1"><FileAudio className="h-4 w-4" /> Audio available</span>
                </div>
              </div>
              <span className="bg-green-100 text-green-700 font-medium px-3 py-1 rounded-md text-sm border border-green-200">
                Outcome: Agreed to return
              </span>
            </div>

            <div className="bg-gray-50 rounded-lg p-4 mb-6 border border-gray-100">
              <h3 className="text-sm font-semibold text-gray-900 flex items-center gap-2 mb-2">
                <Bot className="h-4 w-4 text-blue-600" /> AI Summary
              </h3>
              <p className="text-sm text-gray-700">
                The student confirmed they have been unable to complete Module 3 due to a family event. They committed to finishing the module by this upcoming Friday. No technical issues were reported. Overall tone was positive and receptive.
              </p>
            </div>

            <div className="border border-gray-200 rounded-lg overflow-hidden">
              <div className="bg-gray-50 px-4 py-3 border-b border-gray-200 flex justify-between items-center">
                <span className="text-sm font-medium text-gray-900">Audio Recording</span>
                <button className="text-blue-600 hover:text-blue-700 flex items-center gap-1 text-sm font-medium">
                  <PlayCircle className="h-5 w-5" /> Play Audio
                </button>
              </div>
              <div className="p-4 bg-white">
                <div className="w-full h-12 bg-gray-100 rounded flex items-center justify-center text-xs text-gray-400 border border-gray-200 border-dashed">
                  Audio player visualization placeholder
                </div>
              </div>
            </div>
          </div>

          <div className="border border-gray-200 bg-white rounded-xl shadow-sm flex flex-col h-[400px]">
            <div className="p-4 border-b border-gray-200 bg-gray-50">
              <h3 className="font-semibold text-gray-900">Transcript</h3>
            </div>
            <div className="flex-1 overflow-y-auto p-6 space-y-6">
              <div className="flex gap-4">
                <div className="h-8 w-8 shrink-0 rounded-full bg-blue-100 flex items-center justify-center">
                  <Bot className="h-5 w-5 text-blue-600" />
                </div>
                <div>
                  <div className="text-xs text-gray-500 mb-1">AI Agent • 00:00</div>
                  <div className="bg-gray-100 rounded-2xl rounded-tl-none px-4 py-2 text-sm text-gray-800">
                    Namaste Aarav! Main TAP se call kar rahi hoon. Kaise hain aap? (Hello Aarav! I am calling from TAP. How are you?)
                  </div>
                </div>
              </div>

              <div className="flex gap-4 flex-row-reverse">
                <div className="h-8 w-8 shrink-0 rounded-full bg-green-100 flex items-center justify-center">
                  <User className="h-5 w-5 text-green-600" />
                </div>
                <div className="flex flex-col items-end">
                  <div className="text-xs text-gray-500 mb-1">Aarav • 00:08</div>
                  <div className="bg-blue-600 text-white rounded-2xl rounded-tr-none px-4 py-2 text-sm">
                    Main theek hoon. Kahiye. (I am fine. Tell me.)
                  </div>
                </div>
              </div>

              <div className="flex gap-4">
                <div className="h-8 w-8 shrink-0 rounded-full bg-blue-100 flex items-center justify-center">
                  <Bot className="h-5 w-5 text-blue-600" />
                </div>
                <div>
                  <div className="text-xs text-gray-500 mb-1">AI Agent • 00:12</div>
                  <div className="bg-gray-100 rounded-2xl rounded-tl-none px-4 py-2 text-sm text-gray-800">
                    Aarav, humne dekha ki aapne Module 3 abhi tak complete nahi kiya hai. Kya koi samasya aa rahi hai? (Aarav, we noticed you haven&apos;t completed Module 3 yet. Are you facing any issues?)
                  </div>
                </div>
              </div>

              <div className="flex gap-4 flex-row-reverse">
                <div className="h-8 w-8 shrink-0 rounded-full bg-green-100 flex items-center justify-center">
                  <User className="h-5 w-5 text-green-600" />
                </div>
                <div className="flex flex-col items-end">
                  <div className="text-xs text-gray-500 mb-1">Aarav • 00:20</div>
                  <div className="bg-blue-600 text-white rounded-2xl rounded-tr-none px-4 py-2 text-sm">
                    Nahi madam, bas time nahi mila. Ghar me function tha. (No madam, just didn&apos;t get time. There was a function at home.)
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
