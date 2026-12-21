const membersPanel = document.querySelector(".users_sidebar")
let membersOnline = null

function showMembersOnline(data) {
    membersOnline = data
    membersPanel.querySelector("#members_online").textContent = data ? data.online_count : "—"
    membersPanel.querySelectorAll(".member_status").forEach(dot => {
        const online = data && data.online_ids.includes(Number(dot.dataset.userId))
        dot.classList.toggle("online", Boolean(online))
        dot.title = !data ? "Статус невідомий" : online ? "Онлайн" : "Офлайн"
    })
}

function loadMembers() {
    socket.emit("get_members", {chat_id: chat_id}, html => {
        if (typeof html !== "string") return
        membersPanel.innerHTML = html
        showMembersOnline(membersOnline)
    })
}

socket.on("connect", loadMembers)
if (socket.connected) loadMembers()

socket.on("members_changed", data => {
    if (data.chat_id === chat_id) loadMembers()
})

socket.on("online_update", data => {
    if (data.chat_id === chat_id) showMembersOnline(data)
})

socket.on("disconnect", () => showMembersOnline(null))
