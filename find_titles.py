import win32gui

#def that finds the title of every major process until it finds the last one "CALLBACK"
def win_enum_handler(process_ID, list_of_titles):
    # checks if the window is a major process
    if win32gui.IsWindowVisible(process_ID):
        title = win32gui.GetWindowText(process_ID)
        # if there is a title adds to list
        if title:

            list_of_titles.append((process_ID, title))

# list
windows_list = []

# starts the def and counts the amount
win32gui.EnumWindows(win_enum_handler, windows_list)

#prints all the titles and their process ID
for process_ID, title in windows_list:
    print(f"process_ID: {process_ID} - Title: {title}")
