import { AgentDashboard } from "@/components/app/AgentDashboard";
import { Footer } from "@/components/Footer";
import { Header } from "@/components/Header";
import React from "react";

const AppWorkspacePage = () => {
    return (
        <div className="flex min-h-screen flex-col bg-linear-to-b from-background via-background to-muted/50">
            <Header tone="light" />
            <main className="mx-auto w-full max-w-[1600px] flex-1 px-4 py-6 sm:px-6 sm:py-8 lg:py-10">
                <AgentDashboard />
            </main>
            <Footer tone="light" />
        </div>
    );
};

export default AppWorkspacePage;
